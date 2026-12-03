"""A bounded, observation-driven agent. Each tool result is a durable checkpoint."""
import hashlib
import hmac
import secrets

from .cases import InputError, comparable, normalize
from .sandbox import ToolUnavailable
from .store import Conflict


def _draft(raw):
    return {"case": normalize(raw), "operation": secrets.token_hex(16), "seen": {}, "history": [],
            "approved": False, "phase": "working", "attempts": 0}


def _verifier(secret, salt):
    return hashlib.scrypt(secret.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def new_state(raw, approval_secret):
    if not isinstance(approval_secret, str) or not 10 <= len(approval_secret.strip()) <= 128:
        raise InputError("Choose a private approval phrase between 10 and 128 characters.")
    state = _draft(raw)
    salt = secrets.token_hex(16)
    state["approval_auth"] = {"salt": salt, "hash": _verifier(approval_secret, salt)}
    return state


def event(state, action):
    state["history"] = (state["history"] + [action])[-60:]


def revise(store, code, version, raw):
    current, old = store.read(code)
    if current != version or (old["approved"] and old["phase"] != "sandbox_rejected"):
        raise Conflict("Review the current case before editing.")
    state = _draft(raw)
    if "approval_auth" in old:
        state["approval_auth"] = old["approval_auth"]
    state["history"] = old["history"].copy()
    if "handoff" in old:
        state["handoff"] = old["handoff"]
    event(state, "intake_revised")
    store.save(code, version, state)


def inspect_case(case):
    fields = {"owner": case.get("deceased_name"), "village": case["land"].get("village"),
              "survey": case["land"].get("survey_number"), "rtc": case["names_on_documents"].get("rtc"),
              "dc": case["names_on_documents"].get("death_certificate")}
    missing = [k for k, v in fields.items() if not v]
    missing += [k for k in ("has_will", "dispute") if k not in case]
    concerns = [key for key in ("has_will", "dispute") if case.get(key)]
    names = [fields["owner"], *case["names_on_documents"].values()]
    if len({comparable(n) for n in names if n}) > 1:
        concerns.append("document_names")
    return {"missing": missing, "concerns": concerns}


def next_action(state):
    seen = state["seen"]
    if "intake" not in seen:
        return "inspect_intake"
    if seen["intake"]["concerns"]:
        if state.get("confirmed_document_difference"):
            return "operator_review"
        return "needs_review"
    if seen["intake"]["missing"]:
        return "needs_input"
    if "record" not in seen:
        return "lookup_rtc"
    if seen["record"] is None:
        return "unknown_record"
    record, case = seen["record"], state["case"]
    if (comparable(record["owner"]) != comparable(case["deceased_name"])
            or comparable(record["village"]) != comparable(case["land"]["village"])):
        return "record_mismatch"
    if "packet" not in seen:
        return "prepare_packet"
    if state.get("declined"):
        return "declined"
    if not state["approved"]:
        return "awaiting_approval"
    if seen.get("rejected"):
        return "sandbox_rejected"
    if "receipt" not in seen:
        return "submit_simulation"
    if "status" not in seen:
        return "check_receipt"
    return "complete"


def advance(store, code, sandbox):
    for _ in range(8):
        version, state = store.read(code)
        action = next_action(state)
        seen, case = state["seen"], state["case"]
        try:
            if action == "inspect_intake":
                seen["intake"] = inspect_case(case)
            elif action == "lookup_rtc":
                data = sandbox.call("/rtc/lookup", survey=case["land"]["survey_number"])
                record = data.get("record")
                if "record" not in data or (record is not None and
                        (not isinstance(record, dict) or not all(isinstance(record.get(k), str)
                         for k in ("owner", "village", "survey_number"))
                         or record["survey_number"] != case["land"]["survey_number"])):
                    raise ToolUnavailable()
                seen["record"] = record
            elif action == "prepare_packet":
                seen["packet"] = {"documents_reported": sorted(k for k, v in case["documents"].items() if v),
                                  "simulation_payload": {"operation": state["operation"],
                                                         "parcel": seen["record"]["survey_number"]}}
            elif action == "submit_simulation":
                reply = sandbox.call("/mutation/submit", **seen["packet"]["simulation_payload"])
                receipt = reply.get("receipt")
                if reply.get("decision") == "unknown_parcel":
                    seen["rejected"] = "unknown_parcel"
                elif not isinstance(receipt, str) or not receipt.startswith("SIM-"):
                    raise ToolUnavailable()
                else:
                    seen["receipt"] = receipt
            elif action == "check_receipt":
                status = sandbox.call("/mutation/status", receipt=seen["receipt"]).get("status")
                if status != "sandbox_received":
                    raise ToolUnavailable()
                seen["status"] = status
            else:
                if state["phase"] != action:
                    state["phase"] = action
                    event(state, action)
                    store.save(code, version, state)
                return state
            state["phase"] = "working"
            event(state, action)
        except ToolUnavailable:
            state["phase"] = "retry"
            state["attempts"] += 1
            event(state, "failed_" + action)
            store.save(code, version, state)
            return state
        store.save(code, version, state)
    raise RuntimeError("Workflow step bound exceeded")


def approve(store, code, version, approval_secret):
    latest, state = store.read(code)
    if version != latest or state["phase"] != "awaiting_approval" or next_action(state) != "awaiting_approval":
        raise Conflict("Approval requires the current reviewed packet.")
    auth = state.get("approval_auth")
    if not auth:
        raise InputError("This earlier demo case has no approval phrase. Import its case JSON as a new rehearsal.")
    if not isinstance(approval_secret, str) or not 10 <= len(approval_secret) <= 128 or not hmac.compare_digest(
            _verifier(approval_secret, auth["salt"]), auth["hash"]):
        raise InputError("Check the citizen approval phrase.")
    state["approved"] = True
    state["phase"] = "working"
    event(state, "citizen_approved_simulation")
    store.save(code, version, state)


def decline(store, code, version):
    current, state = store.read(code)
    if current != version or next_action(state) != "awaiting_approval":
        raise Conflict("Review the current case first.")
    state["declined"] = True
    state["phase"] = "declined"
    event(state, "rehearsal_declined")
    store.save(code, version, state)


def confirm_document_difference(store, code, version):
    current, state = store.read(code)
    if current != version or state["phase"] != "needs_review" or "document_names" not in state["seen"]["intake"]["concerns"]:
        raise Conflict("Review the current document differences first.")
    state["confirmed_document_difference"] = True
    state["phase"] = "operator_review"
    event(state, "family_confirmed_document_difference")
    store.save(code, version, state)
