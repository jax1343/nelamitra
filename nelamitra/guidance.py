"""Bilingual case-specific handoff shared by the dashboard and printable summary."""
LABEL = {
    "owner": ("Family's name for the owner", "ಕುಟುಂಬ ತಿಳಿಸಿದ ಮಾಲೀಕರ ಹೆಸರು"),
    "rtc": ("Name on RTC", "ಪಹಣಿಯಲ್ಲಿರುವ ಹೆಸರು"),
    "death_certificate": ("Name on death certificate", "ಮರಣ ಪ್ರಮಾಣಪತ್ರದಲ್ಲಿರುವ ಹೆಸರು"),
    "register": ("Name in demo register", "ಡೆಮೊ ಪಟ್ಟಿಯ ಹೆಸರು"),
    "village": ("Reported village", "ತಿಳಿಸಿದ ಗ್ರಾಮ"),
    "register_village": ("Village in demo register", "ಡೆಮೊ ಪಟ್ಟಿಯ ಗ್ರಾಮ"),
    "survey": ("Survey number", "ಸರ್ವೆ ಸಂಖ್ಯೆ"),
}
QUESTIONS = {
    "source_rtc": ("Can the family check the RTC entry against a copy or original? Otherwise keep the draft for assisted review.",
                   "ಪಹಣಿಯ ಹೆಸರು ಪ್ರತಿ ಅಥವಾ ಮೂಲ ದಾಖಲೆಯೊಂದಿಗೆ ಪರಿಶೀಲಿಸಬಹುದೇ? ಸಾಧ್ಯವಾಗದಿದ್ದರೆ ಕರಡನ್ನು ಸಹಾಯಕ್ಕಾಗಿ ಉಳಿಸಿ."),
    "source_death_certificate": ("Can the family check the death-certificate entry against a copy or original? Otherwise keep the draft for assisted review.",
                                 "ಮರಣ ಪ್ರಮಾಣಪತ್ರದ ಹೆಸರು ಪ್ರತಿ ಅಥವಾ ಮೂಲ ದಾಖಲೆಯೊಂದಿಗೆ ಪರಿಶೀಲಿಸಬಹುದೇ? ಸಾಧ್ಯವಾಗದಿದ್ದರೆ ಕರಡನ್ನು ಸಹಾಯಕ್ಕಾಗಿ ಉಳಿಸಿ."),
    "rtc": ("What name is printed on the RTC? Leave it open if the family cannot check.",
            "ಪಹಣಿಯಲ್ಲಿರುವ ಹೆಸರು ಏನು? ಪರಿಶೀಲಿಸಲಾಗದಿದ್ದರೆ ಖಾಲಿ ಬಿಡಿ."),
    "dc": ("What name is on the death certificate for comparison?",
           "ಹೋಲಿಕೆಗಾಗಿ ಮರಣ ಪ್ರಮಾಣಪತ್ರದಲ್ಲಿರುವ ಹೆಸರು ಏನು?"),
    "owner": ("What name does the family use for the owner?", "ಕುಟುಂಬ ತಿಳಿಸುವ ಮಾಲೀಕರ ಹೆಸರು ಏನು?"),
    "survey": ("Which survey number is on the land record?", "ದಾಖಲೆಯಲ್ಲಿರುವ ಸರ್ವೆ ಸಂಖ್ಯೆ ಯಾವುದು?"),
    "village": ("Which village is named on the record?", "ದಾಖಲೆಯಲ್ಲಿರುವ ಗ್ರಾಮ ಯಾವುದು?"),
    "has_will": ("Does the family report a will?", "ಉಯಿಲು ಇರುವುದಾಗಿ ಕುಟುಂಬ ತಿಳಿಸಿದೆಯೇ?"),
    "dispute": ("Has anyone raised an objection?", "ಯಾರಾದರೂ ಆಕ್ಷೇಪಣೆ ವ್ಯಕ್ತಪಡಿಸಿದ್ದಾರೆಯೇ?"),
    "document_names": ("The two document entries differ. What spelling appears on each original?",
                       "ಎರಡು ದಾಖಲೆಗಳ ನಮೂದುಗಳು ಭಿನ್ನವಾಗಿವೆ. ಪ್ರತಿ ಮೂಲ ದಾಖಲೆಯಲ್ಲಿ ಹೆಸರನ್ನು ಹೇಗೆ ಬರೆದಿದ್ದಾರೆ?"),
    "reported_owner_name": ("The family's draft answer differs from the document entry. Did we hear the name correctly?",
                            "ಕುಟುಂಬ ತಿಳಿಸಿದ ಹೆಸರು ಮತ್ತು ದಾಖಲೆಯ ಹೆಸರು ಭಿನ್ನವಾಗಿವೆ. ನಾವು ಹೆಸರನ್ನು ಸರಿಯಾಗಿ ಕೇಳಿಸಿಕೊಂಡೆವೇ?"),
}

CONCERNS = {
    "dispute": ("Family reported an objection", "ಕುಟುಂಬವು ಆಕ್ಷೇಪಣೆಯನ್ನು ತಿಳಿಸಿದೆ"),
    "has_will": ("Family reported a will", "ಕುಟುಂಬವು ಉಯಿಲು ಇದೆ ಎಂದು ತಿಳಿಸಿದೆ"),
    "document_names": ("RTC and death-certificate entries differ", "ಪಹಣಿ ಮತ್ತು ಮರಣ ಪ್ರಮಾಣಪತ್ರದ ನಮೂದುಗಳು ಭಿನ್ನವಾಗಿವೆ"),
    "reported_owner_name": ("Check the family's draft answer", "ಕುಟುಂಬ ತಿಳಿಸಿದ ಕರಡು ಹೆಸರನ್ನು ಪರಿಶೀಲಿಸಿ"),
}

METHODS = {
    "unknown": ("Source not stated", "ಮೂಲ ತಿಳಿಸಿಲ್ಲ"),
    "memory": ("Recalled by the family", "ಕುಟುಂಬದ ನೆನಪಿನ ಪ್ರಕಾರ"),
    "copy": ("Read from a copy", "ಪ್ರತಿಯಿಂದ ಓದಲಾಗಿದೆ"),
    "original": ("Family checked the original", "ಕುಟುಂಬವು ಮೂಲ ದಾಖಲೆಯನ್ನು ಪರಿಶೀಲಿಸಿದೆ"),
}


def source_notes(case):
    for field in ("rtc", "death_certificate"):
        if case["names_on_documents"].get(field):
            method = METHODS[case.get("document_sources", {}).get(field, "unknown")]
            held = case.get("documents", {}).get(field)
            possession = {True: ("Reported available", "ಲಭ್ಯವಿದೆ ಎಂದು ತಿಳಿಸಿದ್ದಾರೆ"),
                          False: ("Not marked as held", "ಬಳಿ ಇದೆ ಎಂದು ಗುರುತಿಸಿಲ್ಲ"),
                          None: ("Availability unconfirmed", "ಲಭ್ಯತೆ ದೃಢಪಟ್ಟಿಲ್ಲ")}[held]
            yield tuple(f"{label} — {source}; {inventory}" for label, source, inventory in zip(LABEL[field], method, possession))


def evidence(state):
    case = state["case"]
    land = case["land"]
    record = state["seen"].get("record") or {}
    values = {"owner": case.get("deceased_name"), "survey": land.get("survey_number"),
              "village": land.get("village"), **case["names_on_documents"],
              "register": record.get("owner"), "register_village": record.get("village")}
    return [(LABEL[key], value) for key, value in values.items() if key in LABEL and value]


def next_question(state):
    phase = state["phase"]
    intake = state["seen"].get("intake", {})
    if phase == "needs_input":
        return QUESTIONS[intake["missing"][0]]
    if phase == "needs_review":
        if "dispute" in intake["concerns"] or "has_will" in intake["concerns"]:
            return ("Which unresolved issue should the family take to a qualified reviewer?",
                    "ಪರಿಶೀಲಕರೊಂದಿಗೆ ಯಾವ ವಿಚಾರವನ್ನು ಚರ್ಚಿಸಬೇಕು?")
        if "document_names" in intake["concerns"]:
            return QUESTIONS["document_names"]
        return QUESTIONS["reported_owner_name"]
    return {
        "operator_review": ("The family confirmed a difference. Which spelling appears on each original, and who can review it?",
                            "ಕುಟುಂಬ ವ್ಯತ್ಯಾಸ ಖಚಿತಪಡಿಸಿದೆ. ಪ್ರತಿ ಮೂಲ ದಾಖಲೆಯಲ್ಲಿರುವ ಹೆಸರು ಯಾವುದು? ಯಾರು ಪರಿಶೀಲಿಸಬಹುದು?"),
        "sandbox_rejected": ("The demo parcel was rejected. Ask the operator to reconcile the register entry.",
                             "ಡೆಮೊ ಸರ್ವೆ ಸಂಖ್ಯೆ ತಿರಸ್ಕೃತವಾಗಿದೆ. ನಿರ್ವಾಹಕರೊಂದಿಗೆ ದಾಖಲೆಯನ್ನು ಪರಿಶೀಲಿಸಿ."),
        "declined": ("The rehearsal is paused. Revise the case to request a new review.",
                     "ಡೆಮೊ ವಿನಂತಿ ತಡೆಹಿಡಿಯಲಾಗಿದೆ. ಮತ್ತೆ ಪರಿಶೀಲಿಸಲು ವಿವರ ತಿದ್ದಿ."),
        "unknown_record": ("Can the operator check the survey number against the original record?",
                           "ಮೂಲ ದಾಖಲೆಯಲ್ಲಿ ಸರ್ವೆ ಸಂಖ್ಯೆಯನ್ನು ಪರಿಶೀಲಿಸಬಹುದೇ?"),
        "record_mismatch": ("Which entry differs from the demo record? Compare the two sources with the family.",
                            "ಡೆಮೊ ದಾಖಲೆಯೊಂದಿಗೆ ಯಾವ ವಿವರ ಹೊಂದಿಕೆಯಾಗಿಲ್ಲ? ಕುಟುಂಬದೊಂದಿಗೆ ಎರಡನ್ನೂ ಪರಿಶೀಲಿಸಿ."),
        "awaiting_approval": ("Does the citizen approve sending the displayed rehearsal request?",
                              "ತೋರಿಸಿದ ಡೆಮೊ ವಿನಂತಿ ಕಳುಹಿಸಲು ನಾಗರಿಕರ ಒಪ್ಪಿಗೆ ಇದೆಯೇ?"),
        "retry": ("Retry the saved step when the simulator is available.", "ಸೇವೆ ಲಭ್ಯವಾದಾಗ ಉಳಿಸಿದ ಹಂತವನ್ನು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."),
        "complete": ("Keep the simulation receipt with this case.", "ಡೆಮೊ ಸ್ವೀಕೃತಿಯನ್ನು ಪ್ರಕರಣದೊಂದಿಗೆ ಇಟ್ಟುಕೊಳ್ಳಿ."),
    }.get(phase, ("Continue the saved case.", "ಉಳಿಸಿದ ಪ್ರಕರಣ ಮುಂದುವರಿಸಿ."))
