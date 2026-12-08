import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from html import unescape
from pathlib import Path
from unittest.mock import Mock, patch

from nelamitra.cases import InputError, parse_file
from nelamitra.guidance import CONCERNS, evidence, next_question
from nelamitra.packet import packet
from nelamitra.sandbox import Sandbox, ToolUnavailable
from nelamitra.store import AccessError, Conflict, Store
from nelamitra.story import review_mentions, suggestions
from nelamitra.workflow import advance, approve, confirm_document_difference, decline, new_state, revise


ROOT = Path(__file__).resolve().parents[1]
PHRASE = "fictional-test-only"


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(self.tmp.name)
        self.service = Sandbox(self.tmp.name)
        self.addCleanup(self.service.close)
        self.case = parse_file((ROOT / "samples/case_male_clean.json").read_bytes())
        self.code = self.store.create(new_state(self.case, PHRASE))

    def run_case(self):
        return advance(self.store, self.code, self.service)

    def version(self):
        return self.store.read(self.code)[0]

    def receipt_count(self):
        with closing(sqlite3.connect(Path(self.tmp.name) / "sandbox.sqlite3")) as db:
            return db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]

    def test_approval_and_cross_restart_recovery_after_lost_receipt(self):
        self.assertEqual(self.run_case()["phase"], "awaiting_approval")
        self.assertEqual(self.receipt_count(), 0)
        with self.assertRaises(InputError):
            approve(self.store, self.code, self.version(), "some incorrect phrase")
        approve(self.store, self.code, self.version(), PHRASE)
        original = self.service.call

        def lose_response(route, **body):
            result = original(route, **body)
            if route == "/mutation/submit":
                raise ToolUnavailable()
            return result

        with patch.object(self.service, "call", side_effect=lose_response):
            self.assertEqual(self.run_case()["phase"], "retry")
        self.assertEqual(self.receipt_count(), 1)
        version, saved = self.store.read(self.code)
        saved["case"].pop("document_sources")
        self.store.save(self.code, version, saved)
        with_service = Sandbox(self.tmp.name)
        self.addCleanup(with_service.close)
        # A completed submission stays accepted even if the fixture changes before retry.
        with patch.dict("nelamitra.sandbox.REGISTER", {}, clear=True):
            state = advance(Store(self.tmp.name), self.code, with_service)
        self.assertEqual(state["phase"], "complete")
        self.assertEqual(state["seen"]["status"], "sandbox_received")
        self.assertEqual(self.receipt_count(), 1)

    def test_legacy_retry_without_receipt_cannot_start_new_submission(self):
        self.run_case()
        approve(self.store, self.code, self.version(), PHRASE)
        with patch.object(self.service, "call", side_effect=ToolUnavailable()):
            self.assertEqual(self.run_case()["phase"], "retry")
        version, saved = self.store.read(self.code)
        saved["case"].pop("document_sources")
        self.store.save(self.code, version, saved)
        with patch.object(self.service, "call", side_effect=ToolUnavailable()):
            self.assertEqual(self.run_case()["phase"], "retry")
        with patch.object(self.service, "call", wraps=self.service.call) as calls:
            final = self.run_case()
            calls.assert_called_once_with("/mutation/status", operation=saved["operation"])
        self.assertEqual(final["phase"], "needs_input")
        self.assertFalse(final["approved"])
        self.assertEqual(self.receipt_count(), 0)

    def test_dispute_precedes_missing_fields_and_document_discrepancy_stops(self):
        for modifications in ({"dispute": True, "land": {}}, {"has_will": True},
                              {"names_on_documents": {"rtc": "Other name", "death_certificate": "Demo Ravi"}}):
            with self.subTest(fields=list(modifications)):
                revise(self.store, self.code, self.version(), self.case | modifications)
                state = self.run_case()
                self.assertEqual(state["phase"], "needs_review")
                self.assertNotIn("record", state["seen"])
                self.assertTrue(next_question(state)[1])
        confirm_document_difference(self.store, self.code, self.version())
        self.assertEqual(self.run_case()["phase"], "operator_review")
        self.assertEqual(self.receipt_count(), 0)
        revise(self.store, self.code, self.version(), self.case)
        self.assertEqual(self.run_case()["phase"], "awaiting_approval")

    def test_unknown_missing_and_register_mismatch(self):
        for field, value, expected in (("survey_number", "", "needs_input"), ("survey_number", "X", "unknown_record"),
                                        ("village", "Another village", "record_mismatch")):
            case = self.case | {"land": self.case["land"] | {field: value}}
            revise(self.store, self.code, self.version(), case)
            self.assertEqual(self.run_case()["phase"], expected)
        self.assertEqual(self.receipt_count(), 0)

    def test_spoken_answer_is_separate_and_keeps_document_evidence(self):
        suggested = suggestions("My father Ravi passed away.")
        case = self.case | {"deceased_name": suggested["owner"]}
        revise(self.store, self.code, self.version(), case)
        state = self.run_case()
        self.assertEqual(state["seen"]["intake"]["concerns"], ["reported_owner_name"])
        self.assertIn("hear the name", next_question(state)[0])
        self.assertEqual(state["phase"], "needs_review")
        with self.assertRaises(Conflict):
            confirm_document_difference(self.store, self.code, self.version())
        for (en, kn), value in evidence(state):
            self.assertIn(f"{en} / {kn} — {value}", unescape(packet(state)))
        self.assertIn(next_question(state)[0], unescape(packet(state)))
        self.assertNotIn(CONCERNS["document_names"][0], packet(state))
        revise(self.store, self.code, self.version(), self.case)
        self.assertEqual(self.run_case()["phase"], "awaiting_approval")

    def test_missing_document_cannot_be_confirmed_as_a_conflict(self):
        for field, missing in (("rtc", "dc"), ("death_certificate", "rtc")):
            case = self.case | {"names_on_documents": {field: "Ravi Kumar"}}
            revise(self.store, self.code, self.version(), case)
            state = self.run_case()
            self.assertEqual(state["phase"], "needs_input")
            self.assertIn(missing, state["seen"]["intake"]["missing"])
            self.assertNotIn("document_names", state["seen"]["intake"]["concerns"])
            with self.assertRaises(Conflict):
                confirm_document_difference(self.store, self.code, self.version())

    def test_three_distinct_sources_and_other_concerns_survive_handoff_and_edit(self):
        case = self.case | {"deceased_name": "Ravi", "has_will": True, "dispute": True,
                            "names_on_documents": {"rtc": "Ravi Kumar", "death_certificate": "Ravi K."}}
        revise(self.store, self.code, self.version(), case)
        state = self.run_case()
        self.assertEqual(set(state["seen"]["intake"]["concerns"]), set(CONCERNS))
        confirm_document_difference(self.store, self.code, self.version())
        _, handed_off = self.store.read(self.code)
        for en, kn in CONCERNS.values():
            self.assertIn(en, unescape(packet(handed_off)))
            self.assertIn(kn, packet(handed_off))
        case.update(deceased_name="Ravi Kumar", names_on_documents={"rtc": "Ravi Kumar", "death_certificate": "Ravi Kumar"})
        revise(self.store, self.code, self.version(), case)
        state = self.run_case()
        self.assertEqual(state["phase"], "needs_review")
        self.assertEqual(set(state["seen"]["intake"]["concerns"]), {"has_will", "dispute"})
        self.assertEqual(self.receipt_count(), 0)

    def test_legacy_false_confirmation_repaired_once_before_handoff_or_approval(self):
        state = self.run_case()
        state["case"]["deceased_name"] = "Ravi"
        state["seen"]["intake"]["concerns"] = ["document_names"]
        state.update(phase="operator_review", confirmed_document_difference=True, handoff="Ask about the spelling")
        state["history"].append("family_confirmed_document_difference")
        self.store.save(self.code, self.version(), state)
        version, recovered = Store(self.tmp.name).read(self.code)
        self.assertEqual(recovered["phase"], "needs_review")
        self.assertNotIn("confirmed_document_difference", recovered)
        self.assertEqual(recovered["history"][:-1], state["history"])
        self.assertEqual(recovered["handoff"], state["handoff"])
        self.assertEqual(recovered["seen"]["intake"]["concerns"], ["reported_owner_name"])
        self.assertEqual(self.store.read(self.code), (version, recovered))
        with self.assertRaises(Conflict):
            confirm_document_difference(self.store, self.code, version)
        with self.assertRaises(Conflict):
            approve(self.store, self.code, version, PHRASE)
        self.assertEqual(self.receipt_count(), 0)

    def test_recheck_completed_legacy_case_preserves_receipt_and_never_calls_tools(self):
        self.run_case()
        approve(self.store, self.code, self.version(), PHRASE)
        state = self.run_case()
        receipt = state["seen"]["receipt"]
        state["seen"]["intake"]["concerns"] = ["document_names"]
        self.store.save(self.code, self.version(), state)
        with patch.object(self.service, "call", side_effect=AssertionError("receipt replay")):
            recovered = self.run_case()
        self.assertEqual(recovered["phase"], "complete")
        self.assertEqual(recovered["seen"]["receipt"], receipt)
        self.assertEqual(recovered["seen"]["intake"]["concerns"], [])
        self.assertEqual(self.receipt_count(), 1)

    def test_decline_and_stale_approval(self):
        self.run_case()
        old = self.version()
        decline(self.store, self.code, old)
        self.assertEqual(self.run_case()["phase"], "declined")
        revise(self.store, self.code, self.version(), self.case)
        self.run_case()
        with self.assertRaises(Conflict):
            approve(self.store, self.code, old, PHRASE)
        self.assertEqual(self.receipt_count(), 0)

    def test_rejected_parcel_can_be_corrected_and_requires_new_approval(self):
        self.run_case()
        approve(self.store, self.code, self.version(), PHRASE)
        with patch.dict("nelamitra.sandbox.REGISTER", {}, clear=True):
            self.assertEqual(self.run_case()["phase"], "sandbox_rejected")
        revise(self.store, self.code, self.version(), self.case)
        self.assertEqual(self.run_case()["phase"], "awaiting_approval")
        self.assertEqual(self.receipt_count(), 0)

    def test_private_record_and_printable_handoff(self):
        state = self.run_case()
        state["handoff"] = "<Check the spelling>"
        self.store.save(self.code, self.version(), state)
        self.assertIn("&lt;Check the spelling&gt;", packet(state))
        for secret in (self.code, PHRASE, "Demo Ravi"):
            self.assertNotIn(secret.encode(), self.store.path.read_bytes())
        self.store.delete(self.code, self.version())
        with self.assertRaises(AccessError):
            self.store.read(self.code)

    def test_source_inventory_and_memory_block_even_with_matching_names(self):
        for patch_case in ({"documents": {"rtc": False, "death_certificate": False}},
                           {"document_sources": {"rtc": "memory", "death_certificate": "copy"}},
                           {"document_sources": {}}):
            revise(self.store, self.code, self.version(), self.case | patch_case)
            state = self.run_case()
            self.assertEqual(state["phase"], "needs_input")
            self.assertIn("source_rtc", state["seen"]["intake"]["missing"])
            with self.assertRaises(Conflict):
                approve(self.store, self.code, self.version(), PHRASE)
            self.assertNotIn("packet", state["seen"])
        self.assertEqual(self.receipt_count(), 0)
        self.assertIn("Source not stated", packet(state))
        revise(self.store, self.code, self.version(), self.case)
        self.assertEqual(self.run_case()["phase"], "awaiting_approval")

    def test_legacy_pending_approval_rechecks_document_basis(self):
        state = self.run_case()
        del state["case"]["document_sources"]
        self.store.save(self.code, self.version(), state)
        version, reopened = self.store.read(self.code)
        self.assertEqual(reopened["phase"], "needs_input")
        with self.assertRaises(Conflict):
            approve(self.store, self.code, version, PHRASE)

    def test_memory_cannot_confirm_conflicting_originals(self):
        case = self.case | {"names_on_documents": {"rtc":"Demo Ravi", "death_certificate":"Demo R."},
                            "document_sources": {"rtc":"memory", "death_certificate":"copy"}}
        revise(self.store, self.code, self.version(), case)
        self.run_case()
        with self.assertRaises(Conflict):
            confirm_document_difference(self.store, self.code, self.version())
        self.assertEqual(self.receipt_count(), 0)


class StoryTest(unittest.TestCase):
    def test_synthetic_regressions_and_verbatim_review_prompts(self):
        for label, story, fields, topics in json.loads((ROOT / "tests/story_cases.json").read_text(encoding="utf8")):
            with self.subTest(label=label):
                self.assertEqual(suggestions(story), fields)
                mentions = review_mentions(story)
                self.assertEqual(set(mentions), set(topics))
                self.assertTrue(all(s in story for sentences in mentions.values() for s in sentences))
    def test_two_languages_and_ambiguous_name(self):
        self.assertEqual(suggestions("Owner: Demo Ravi, village: Demo Village, survey number: DEMO-45."),
                         {"owner": "Demo Ravi", "village": "Demo Village", "survey": "DEMO-45"})
        self.assertEqual(suggestions("ಮಾಲೀಕರ ಹೆಸರು: ರವಿ, ಗ್ರಾಮ: ಮಾದರಿ, ಸರ್ವೆ ಸಂಖ್ಯೆ: 45/2"),
                         {"owner": "ರವಿ", "village": "ಮಾದರಿ", "survey": "45/2"})
        self.assertNotIn("owner", suggestions("Owner: Ravi, owner: Raju"))
        self.assertEqual(suggestions("My father Demo Ravi passed away. Our survey number is DEMO-45."),
                         {"owner": "Demo Ravi", "survey": "DEMO-45"})
        self.assertEqual(suggestions("ನನ್ನ ತಂದೆ ರವಿ ನಿಧನರಾದರು.")["owner"], "ರವಿ")

    @patch.dict(os.environ, {"LYZR_API_KEY": "test", "LYZR_AGENT_ID": "test"})
    @patch("nelamitra.story.requests.post")
    def test_lyzr_requires_consent_and_checks_model_values(self, post):
        with self.assertRaises(InputError):
            suggestions("My father Ravi lived here.", use_lyzr=True)
        post.assert_not_called()
        post.return_value = Mock()
        post.return_value.json.return_value = {"response": json.dumps({"owner": "Ravi", "survey": "invented", "submit": "yes"})}
        self.assertEqual(suggestions("My father Ravi lived here.", use_lyzr=True, consent=True), {"owner": "Ravi"})
        post.return_value.json.return_value = {"response": "bad JSON"}
        with self.assertRaises(InputError):
            suggestions("My father Ravi lived here.", use_lyzr=True, consent=True)
