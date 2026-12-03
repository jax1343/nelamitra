import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from nelamitra.cases import InputError, parse_file
from nelamitra.guidance import next_question
from nelamitra.packet import packet
from nelamitra.sandbox import Sandbox, ToolUnavailable
from nelamitra.store import AccessError, Conflict, Store
from nelamitra.story import suggestions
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
        with_service = Sandbox(self.tmp.name)
        self.addCleanup(with_service.close)
        state = advance(Store(self.tmp.name), self.code, with_service)
        self.assertEqual(state["phase"], "complete")
        self.assertEqual(state["seen"]["status"], "sandbox_received")
        self.assertEqual(self.receipt_count(), 1)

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


class StoryTest(unittest.TestCase):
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
