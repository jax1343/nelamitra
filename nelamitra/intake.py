"""Source-aware intake findings, shared by case execution and saved-case recovery."""
from .cases import comparable


def evidence_to_check(case):
    return [key for key, name in case["names_on_documents"].items() if name and (
        not case.get("documents", {}).get(key) or
        case.get("document_sources", {}).get(key) not in ("copy", "original"))]


def inspect_case(case):
    documents = case["names_on_documents"]
    fields = {"owner": case.get("deceased_name"), "village": case["land"].get("village"),
              "survey": case["land"].get("survey_number"), "rtc": documents.get("rtc"),
              "dc": documents.get("death_certificate")}
    missing = [key for key, value in fields.items() if not value]
    missing.extend(key for key in ("has_will", "dispute") if key not in case)
    missing.extend("source_" + key for key in evidence_to_check(case))
    concerns = [key for key in ("has_will", "dispute") if case.get(key)]
    document_names = {comparable(value) for value in (fields["rtc"], fields["dc"]) if value}
    if len(document_names) == 2:
        concerns.append("document_names")
    if fields["owner"] and document_names and comparable(fields["owner"]) not in document_names:
        concerns.append("reported_owner_name")
    return {"missing": missing, "concerns": concerns}


def intake_pause(intake, confirmed):
    concerns = intake["concerns"]
    if confirmed and "document_names" in concerns:
        return "operator_review"
    if any(key in concerns for key in ("dispute", "has_will", "document_names")):
        return "needs_review"
    if intake["missing"]:
        return "needs_input"
    if "reported_owner_name" in concerns:
        return "needs_review"
    return None


def refresh_saved_intake(state):
    """Repair cached findings without running tools or reopening a receipted request."""
    seen = state["seen"]
    if "intake" not in seen:
        return False
    fresh = inspect_case(state["case"])
    invalid_confirmation = state.get("confirmed_document_difference") and (
        "document_names" not in fresh["concerns"] or evidence_to_check(state["case"]))
    if seen["intake"] == fresh and not invalid_confirmation:
        return False
    seen["intake"] = fresh
    if invalid_confirmation:
        state.pop("confirmed_document_difference")
    if "receipt" not in seen:
        pause = intake_pause(fresh, state.get("confirmed_document_difference"))
        if pause and state["approved"] and state["phase"] == "retry" and "failed_submit_simulation" in state["history"]:
            state["check_prior_submission"] = True
        elif pause:
            state["approved"] = False
            state["phase"] = pause
        elif state["phase"] in ("needs_input", "needs_review", "operator_review"):
            state["phase"] = "working"
    state["history"].append("intake_sources_rechecked")
    return True
