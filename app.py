"""Run with python -m streamlit run app.py."""
import json
import os
import sqlite3
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import declare_component

from nelamitra.cases import InputError, clean, parse_file
from nelamitra.family import person_form
from nelamitra.guidance import CONCERNS, METHODS, next_question, source_notes
from nelamitra.intake import evidence_to_check
from nelamitra.packet import packet
from nelamitra.presentation import case_sources, home_header, masthead, sample_case, source_list
from nelamitra.sandbox import Sandbox
from nelamitra.speech import transcribe
from nelamitra.store import AccessError, Conflict, Store
from nelamitra.story import review_mentions, suggestions
from nelamitra.workflow import advance, approve, confirm_document_difference, decline, new_state, revise


st.set_page_config(page_title="Nelamitra · ನೆಲಮಿತ್ರ", page_icon="🌾", layout="centered")
s = st.session_state
browser_voice = declare_component("voice_answer", path=str(Path(__file__).parent / "nelamitra/browser_voice"))
lang = masthead()


def t(en, kn):
    return kn if lang == "ಕನ್ನಡ" else en


@st.cache_resource
def services(path):
    return Store(path), Sandbox(path)


def lock():
    s.clear()
    s.return_language = lang
    st.rerun()


def start_edit(raw, version=None):
    s.edit = raw
    s.edit_version = version
    s.editing = True
    for key in list(s):
        if key.startswith("input_") or key in ("voice_text", "voice_audio", "voice_consent", "proposed", "proposal_story"):
            del s[key]


def story_input(labels):
    microphone, transcript = st.columns([1, 1.18], gap="large")
    with microphone:
        st.subheader(t("Speak an answer", "ಮಾತಿನ ಮೂಲಕ ಉತ್ತರಿಸಿ"))
        targets = {"story": t("Describe the whole case", "ಪ್ರಕರಣದ ವಿವರ ಹೇಳಿ"), **labels}
        target = st.selectbox(t("What would you like to say?", "ನೀವು ಏನು ಹೇಳಲು ಬಯಸುತ್ತೀರಿ?"), list(targets), format_func=targets.get)
        voice = browser_voice(target=target, lang=t("en-IN", "kn-IN"), prompt=targets[target],
            listen=t("Hear the field name", "ವಿವರದ ಹೆಸರನ್ನು ಕೇಳಿ"), record=t("Dictate an answer", "ಬ್ರೌಸರ್ ಧ್ವನಿ ಸೇವೆಗೆ ಒಪ್ಪಿಗೆ ನೀಡಿ"),
            notice=t("Your browser may send audio to its speech service when you allow dictation.",
                     "ಒಪ್ಪಿಗೆ ನೀಡಿದಾಗ ನಿಮ್ಮ ಬ್ರೌಸರ್ ಧ್ವನಿಯನ್ನು ತನ್ನ ಧ್ವನಿ ಸೇವೆಗೆ ಕಳುಹಿಸಬಹುದು."),
            listening=t("Listening…", "ಆಲಿಸಲಾಗುತ್ತಿದೆ…"), label=t("Review the words", "ಪಠ್ಯ ಪರಿಶೀಲಿಸಿ"),
            use=t("Use this answer", "ಈ ಉತ್ತರ ಬಳಸಿ"),
            fallback=t("Voice unavailable here. Type below or use your keyboard microphone.",
                       "ಇಲ್ಲಿ ಧ್ವನಿ ಲಭ್ಯವಿಲ್ಲ. ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಕೀಬೋರ್ಡ್ ಮೈಕ್ ಬಳಸಿ."), key="input_browser")
        if isinstance(voice, dict) and voice.get("id") != s.get("last_voice"):
            s.last_voice = voice.get("id")
            if voice.get("target") in targets:
                s["input_" + voice["target"]] = clean(voice.get("value"), 1500 if voice["target"] == "story" else 180)
        if os.getenv("SARVAM_API_KEY"):
            audio = st.audio_input(t("Record up to 30 seconds", "ಗರಿಷ್ಠ 30 ಸೆಕೆಂಡು ದಾಖಲಿಸಿ"), key="voice_audio")
            consent = st.checkbox(t("Send this recording to Sarvam for transcription",
                                    "ಈ ಧ್ವನಿಯನ್ನು ಪಠ್ಯಕ್ಕೆ ಬದಲಾಯಿಸಲು ಸರ್ವಮ್‌ಗೆ ಕಳುಹಿಸಿ"), key="voice_consent")
            if st.button(t("Transcribe", "ಪಠ್ಯಕ್ಕೆ ಬದಲಾಯಿಸಿ"), disabled=not (audio and consent)):
                s.pop("voice_text", None)
                s.voice_target = target
                with st.spinner(t("Transcribing your recording…", "ಧ್ವನಿಯನ್ನು ಪಠ್ಯಕ್ಕೆ ಬದಲಾಯಿಸಲಾಗುತ್ತಿದೆ…")):
                    s.voice_text = transcribe(audio.getvalue(), t("en-IN", "kn-IN"), consent=consent,
                                          limit=1500 if target == "story" else 180)
            if "voice_text" in s:
                st.text_input(t("Check transcript", "ಪಠ್ಯ ಪರಿಶೀಲಿಸಿ"), key="voice_text",
                              max_chars=1500 if s.voice_target == "story" else 180)
                if st.button(t("Use answer", "ಉತ್ತರ ಬಳಸಿ") + " · " + targets[s.voice_target]):
                    s["input_" + s.voice_target] = s.pop("voice_text")
    with transcript:
        st.subheader(t("Review your words", "ನಿಮ್ಮ ಪಠ್ಯ ಪರಿಶೀಲಿಸಿ"))
        story = st.text_area(t("Describe your fictional case", "ನಿಮ್ಮ ಕಾಲ್ಪನಿಕ ಪ್ರಕರಣದ ವಿವರ ತಿಳಿಸಿ"), key="input_story",
                             max_chars=1500, placeholder=t("Owner: Demo Ravi, village: Demo Village, survey number: DEMO-45",
                             "ಮಾಲೀಕರ ಹೆಸರು: ಡೆಮೊ ರವಿ, ಗ್ರಾಮ: ಮಾದರಿ ಗ್ರಾಮ, ಸರ್ವೆ ಸಂಖ್ಯೆ: DEMO-46"))
        remote = False
        if os.getenv("LYZR_API_KEY") and os.getenv("LYZR_AGENT_ID"):
            remote = st.checkbox(t("Send this fictional story to Lyzr for AI suggestions",
                                   "AI ಸಲಹೆಗಳಿಗಾಗಿ ಈ ಕಾಲ್ಪನಿಕ ವಿವರಣೆಯನ್ನು Lyzr ಗೆ ಕಳುಹಿಸಿ"), key="input_lyzr")
        if st.button(t("Suggest fields", "ವಿವರಗಳನ್ನು ಸೂಚಿಸಿ"), disabled=not story.strip()):
            s.pop("proposed", None)
            with st.spinner(t("Reading your account…", "ನಿಮ್ಮ ವಿವರ ಓದಲಾಗುತ್ತಿದೆ…")):
                s.proposed = suggestions(story, use_lyzr=remote, consent=remote)
            s.proposal_story = story
        if s.get("proposal_story") == story and "proposed" in s:
            if s.proposed:
                for field, value in s.proposed.items():
                    st.text(f"{labels[field]} · {value}")
                if st.button(t("Copy these suggestions into the interview", "ಈ ವಿವರಗಳನ್ನು ಸಂದರ್ಶನಕ್ಕೆ ಸೇರಿಸಿ")):
                    for field, value in s.proposed.items():
                        s["input_" + field] = value
                    del s.proposed
            else:
                st.info(t("No clear fields found. Enter or dictate the details below.",
                          "ಸ್ಪಷ್ಟ ವಿವರಗಳು ಸಿಗಲಿಲ್ಲ. ಕೆಳಗೆ ವಿವರಗಳನ್ನು ಭರ್ತಿ ಮಾಡಿ."))


def interview(store):
    raw = s.edit
    land = raw.get("land", {})
    names = raw.get("names_on_documents", {})
    labels = {"owner": t("Name the family uses for the owner", "ಕುಟುಂಬ ತಿಳಿಸಿದ ಮಾಲೀಕರ ಹೆಸರು"), "village": t("Village", "ಗ್ರಾಮ"),
              "survey": t("Survey number", "ಸರ್ವೆ ಸಂಖ್ಯೆ"), "rtc": t("Name on RTC", "ಪಹಣಿಯಲ್ಲಿರುವ ಹೆಸರು"),
              "dc": t("Name on death certificate", "ಮರಣ ಪ್ರಮಾಣಪತ್ರದಲ್ಲಿರುವ ಹೆಸರು")}
    initial = [raw.get("deceased_name", ""), land.get("village", ""), land.get("survey_number", ""),
               names.get("rtc", ""), names.get("death_certificate", "")]
    for key, value in zip(labels, initial):
        s.setdefault("input_" + key, value)
    st.title(t("Tell us about the land", "ಜಮೀನಿನ ವಿವರ ನೀಡಿ"))
    st.caption(t("Use fictional details. You can leave unknown answers blank.",
                 "ಕಾಲ್ಪನಿಕ ವಿವರ ಬಳಸಿ. ತಿಳಿಯದ ಉತ್ತರಗಳನ್ನು ಖಾಲಿ ಬಿಡಬಹುದು."))
    if raw:
        with st.expander(t("Add or dictate a family account", "ಕುಟುಂಬದ ವಿವರ ಬರೆಯಿರಿ ಅಥವಾ ಹೇಳಿ"), icon=":material/mic:"):
            story_input(labels)
    else:
        story_input(labels)
    values = {}
    docs = raw.get("documents", {}).copy()
    methods = {}
    with st.container(key="evidenceForm"):
        st.subheader(t("Whose name is on each record?", "ಪ್ರತಿ ದಾಖಲೆಯಲ್ಲಿ ಯಾರ ಹೆಸರಿದೆ?"))
        values["owner"] = st.text_input(labels["owner"], key="input_owner", max_chars=180)
        for column, field in zip(st.columns(2), ("rtc", "dc")):
            values[field] = column.text_input(labels[field], key="input_" + field, max_chars=180)
            doc = "rtc" if field == "rtc" else "death_certificate"
            methods[doc] = column.selectbox(t("Source of this name", "ಈ ಹೆಸರಿನ ಮೂಲ") + " · " + labels[field],
                list(METHODS), index=list(METHODS).index(raw.get("document_sources", {}).get(doc, "unknown")),
                format_func=lambda key: t(*METHODS[key]), key="input_source_" + doc)
            held_label = t("I have the RTC", "ನನ್ನ ಬಳಿ ಪಹಣಿ ಇದೆ") if field == "rtc" else t(
                "I have the death certificate", "ನನ್ನ ಬಳಿ ಮರಣ ಪ್ರಮಾಣಪತ್ರ ಇದೆ")
            docs[doc] = column.checkbox(held_label, value=docs.get(doc, False), key="input_doc_" + doc)
        st.subheader(t("Which land is this about?", "ಇದು ಯಾವ ಜಮೀನಿನ ಬಗ್ಗೆ?"))
        for column, field in zip(st.columns(2), ("village", "survey")):
            values[field] = column.text_input(labels[field], key="input_" + field, max_chars=180)
    extra_land = {}
    with st.expander(t("Other land details", "ಜಮೀನಿನ ಇತರ ವಿವರ")):
        for k, label in [("taluk", t("Taluk", "ತಾಲ್ಲೂಕು")), ("district", t("District", "ಜಿಲ್ಲೆ")),
                         ("extent", t("Extent as written on the RTC", "ಪಹಣಿಯಲ್ಲಿರುವ ವಿಸ್ತೀರ್ಣ"))]:
            extra_land[k] = st.text_input(label, land.get(k, ""), key="input_" + k, max_chars=180)
    yn = {None: t("Choose", "ಆಯ್ಕೆ ಮಾಡಿ"), False: t("No", "ಇಲ್ಲ"), True: t("Yes", "ಹೌದು")}
    answers = {}
    mentions = review_mentions(s.get("input_story", ""))
    for key, label in [("has_will", t("Is there a will?", "ಉಯಿಲು ಇದೆಯೇ?")),
                       ("dispute", t("Does anyone dispute this case?", "ಈ ಪ್ರಕರಣದ ಬಗ್ಗೆ ಆಕ್ಷೇಪಣೆ ಇದೆಯೇ?"))]:
        for excerpt in mentions.get(key, []):
            st.text(t("From your account · ", "ನಿಮ್ಮ ವಿವರಣೆಯಿಂದ · ") + excerpt)
        answers[key] = st.selectbox(label, list(yn), index=list(yn).index(raw.get(key)),
                                    format_func=yn.get, key="input_" + key)
    with st.expander(t("Family and document inventory", "ಕುಟುಂಬ ಮತ್ತು ದಾಖಲೆಗಳ ವಿವರ")):
        if raw.get("children") or raw.get("spouses"):
            st.json({"children": raw.get("children", []), "spouses": raw.get("spouses", [])})
        children = list(raw.get("children", []))
        count = st.number_input(t("Additional children", "ಸೇರಿಸಬೇಕಾದ ಮಕ್ಕಳ ಸಂಖ್ಯೆ"), 0,
                                20 - len(children), 0, key="input_count") if len(children) < 20 else 0
        for idx in range(count):
            children.append(person_form(f"input_child{idx}_", t("Child", "ಮಗು") + f" {idx+1}", True, t))
        spouse = st.text_input(t("Additional spouse name (optional)", "ಸಂಗಾತಿಯ ಹೆಸರು (ಐಚ್ಛಿಕ)"),
                               key="input_spouse", max_chars=180)
    with st.container(key="signoff"):
        st.subheader(t("Save your draft", "ನಿಮ್ಮ ಕರಡನ್ನು ಉಳಿಸಿ"))
    phrase = ""
    if "code" not in s:
        phrase = st.text_input(t("Citizen chooses a private approval phrase (10 or more characters)",
                                 "ನಾಗರಿಕರು ಖಾಸಗಿ ಒಪ್ಪಿಗೆ ಪದಗುಚ್ಛ ಆರಿಸಿ (ಕನಿಷ್ಠ 10 ಅಕ್ಷರಗಳು)"),
                               type="password", key="input_enrol", max_chars=128)
    consent = st.checkbox(t("Save these fictional details and check the survey in the local demo register",
                            "ಈ ಕಾಲ್ಪನಿಕ ವಿವರಗಳನ್ನು ಉಳಿಸಿ ಮತ್ತು ಸ್ಥಳೀಯ ಡೆಮೊ ಪಟ್ಟಿಯಲ್ಲಿ ಸರ್ವೆ ಸಂಖ್ಯೆಯನ್ನು ಪರಿಶೀಲಿಸಿ"),
                          key="input_consent")
    if "code" not in s and phrase and len(phrase.strip()) < 10:
        st.warning(t("Use at least 10 characters for the private phrase.", "ಖಾಸಗಿ ಪದಗುಚ್ಛಕ್ಕೆ ಕನಿಷ್ಠ 10 ಅಕ್ಷರ ಬಳಸಿ."))
    if st.button(t("Save and continue", "ಉಳಿಸಿ ಮತ್ತು ಮುಂದುವರಿಸಿ"), type="primary", disabled=not consent or ("code" not in s and len(phrase.strip()) < 10)):
        case = dict(raw, deceased_name=values["owner"], land=land | extra_land | dict(village=values["village"],
                    survey_number=values["survey"]), names_on_documents={"rtc": values["rtc"],
                    "death_certificate": values["dc"]}, children=children, documents=docs, document_sources=methods)
        for k, v in answers.items():
            if v is not None:
                case[k] = v
            else:
                case.pop(k, None)
        if spouse.strip():
            case["spouses"] = [*raw.get("spouses", []), {"name": spouse}]
        if "code" in s:
            revise(store, s.code, s.edit_version, case)
        else:
            state = new_state(case, phrase)
            if s.get("assisted"):
                state["history"].append("citizen_requested_cafe_assistance")
            s.code = store.create(state)
        s.editing = False
        st.rerun()


PHASE = {
    "operator_review": ("Document discrepancy saved for the café reviewer.", "ದಾಖಲೆ ವ್ಯತ್ಯಾಸವನ್ನು ಕೆಫೆ ಪರಿಶೀಲಕರಿಗೆ ಉಳಿಸಲಾಗಿದೆ."),
    "sandbox_rejected": ("Simulator could not accept this parcel.", "ಡೆಮೊ ಸೇವೆ ಈ ಸರ್ವೆ ಸಂಖ್ಯೆಯನ್ನು ಸ್ವೀಕರಿಸಲಿಲ್ಲ."),
    "declined": ("The citizen declined. The request is paused.", "ನಾಗರಿಕರು ಒಪ್ಪಿಗೆ ನೀಡಿಲ್ಲ. ವಿನಂತಿಯನ್ನು ತಡೆಹಿಡಿಯಲಾಗಿದೆ."),
    "needs_input": ("Fill in the missing answers.", "ಬಾಕಿ ಉಳಿದ ವಿವರಗಳನ್ನು ಭರ್ತಿ ಮಾಡಿ."),
    "needs_review": ("Pause for human review.", "ತಜ್ಞರ ಪರಿಶೀಲನೆ ಅಗತ್ಯ."),
    "unknown_record": ("Survey number absent from the demo register.", "ಡೆಮೊ ಪಟ್ಟಿಯಲ್ಲಿ ಸರ್ವೆ ಸಂಖ್ಯೆ ಸಿಗಲಿಲ್ಲ."),
    "record_mismatch": ("The synthetic record differs. Check the name and village.", "ಡೆಮೊ ದಾಖಲೆಯ ಹೆಸರು ಮತ್ತು ಗ್ರಾಮ ಪರಿಶೀಲಿಸಿ."),
    "awaiting_approval": ("Review before sending to the local sandbox.", "ಸ್ಥಳೀಯ ಸ್ಯಾಂಡ್‌ಬಾಕ್ಸ್‌ಗೆ ಕಳುಹಿಸುವ ಮೊದಲು ಪರಿಶೀಲಿಸಿ."),
    "retry": ("Sandbox unavailable. Your progress is saved.", "ಸ್ಯಾಂಡ್‌ಬಾಕ್ಸ್ ಲಭ್ಯವಿಲ್ಲ. ನಿಮ್ಮ ಪ್ರಗತಿ ಉಳಿಸಲಾಗಿದೆ."),
    "complete": ("The local sandbox acknowledged the rehearsal.", "ಸ್ಥಳೀಯ ಸ್ಯಾಂಡ್‌ಬಾಕ್ಸ್ ಡೆಮೊ ವಿನಂತಿಯನ್ನು ಸ್ವೀಕರಿಸಿದೆ.")
}
MISSING = {"owner": ("Owner name", "ಮಾಲೀಕರ ಹೆಸರು"), "village": ("Village", "ಗ್ರಾಮ"),
           "source_rtc": ("RTC available for comparison and name source", "ಹೋಲಿಕೆಗೆ ಪಹಣಿ ಮತ್ತು ಹೆಸರಿನ ಮೂಲ"),
           "source_death_certificate": ("Death certificate available for comparison and name source", "ಹೋಲಿಕೆಗೆ ಮರಣ ಪ್ರಮಾಣಪತ್ರ ಮತ್ತು ಹೆಸರಿನ ಮೂಲ"),
           "rtc": ("Name on RTC", "ಪಹಣಿಯಲ್ಲಿರುವ ಹೆಸರು"), "dc": ("Name on death certificate", "ಮರಣ ಪ್ರಮಾಣಪತ್ರದಲ್ಲಿರುವ ಹೆಸರು"),
           "survey": ("Survey number", "ಸರ್ವೆ ಸಂಖ್ಯೆ"), "has_will": ("Will", "ಉಯಿಲು"),
           "dispute": ("Family dispute", "ಕುಟುಂಬದ ಆಕ್ಷೇಪಣೆ")}

STEPS = {
    **PHASE,
    "inspect_intake": ("Checked the intake answers", "ನಮೂದಿಸಿದ ವಿವರ ಪರಿಶೀಲಿಸಲಾಗಿದೆ"),
    "lookup_rtc": ("Looked up the parcel in the demo register", "ಡೆಮೊ ಪಟ್ಟಿಯಲ್ಲಿ ಜಮೀನನ್ನು ಹುಡುಕಲಾಗಿದೆ"),
    "prepare_packet": ("Prepared the rehearsal request", "ಡೆಮೊ ವಿನಂತಿ ಸಿದ್ಧಪಡಿಸಲಾಗಿದೆ"),
    "intake_revised": ("Saved the family's corrections", "ಕುಟುಂಬದ ತಿದ್ದುಪಡಿಗಳನ್ನು ಉಳಿಸಲಾಗಿದೆ"),
    "intake_sources_rechecked": ("Rechecked the saved source names", "ಉಳಿಸಿದ ಹೆಸರುಗಳನ್ನು ಮತ್ತೆ ಪರಿಶೀಲಿಸಲಾಗಿದೆ"),
    "handoff_updated": ("Saved the café handoff note", "ಕೆಫೆ ಹಸ್ತಾಂತರ ಟಿಪ್ಪಣಿ ಉಳಿಸಲಾಗಿದೆ"),
    "family_confirmed_document_difference": ("Family confirmed the originals differ", "ಮೂಲ ದಾಖಲೆಗಳಲ್ಲಿ ವ್ಯತ್ಯಾಸವಿದೆ ಎಂದು ಕುಟುಂಬ ದೃಢಪಡಿಸಿದೆ"),
    "citizen_requested_cafe_assistance": ("Citizen requested café help", "ನಾಗರಿಕರು ಕೆಫೆ ಸಹಾಯ ಕೋರಿದ್ದಾರೆ"),
    "citizen_approved_simulation": ("Citizen approved the rehearsal", "ನಾಗರಿಕರು ಡೆಮೊಗೆ ಒಪ್ಪಿಗೆ ನೀಡಿದ್ದಾರೆ"),
    "rehearsal_declined": ("Citizen declined the rehearsal", "ನಾಗರಿಕರು ಡೆಮೊ ನಿರಾಕರಿಸಿದ್ದಾರೆ"),
    "submit_simulation": ("Sent the approved local request", "ಒಪ್ಪಿಗೆ ಪಡೆದ ಸ್ಥಳೀಯ ವಿನಂತಿ ಕಳುಹಿಸಲಾಗಿದೆ"),
    "check_receipt": ("Verified the simulation receipt", "ಡೆಮೊ ಸ್ವೀಕೃತಿ ಪರಿಶೀಲಿಸಲಾಗಿದೆ"),
}


def dashboard(store, sandbox):
    version, state = store.read(s.code)
    if state["phase"] == "working":
        with st.spinner(t("Checking the saved case…", "ಉಳಿಸಿದ ಪ್ರಕರಣ ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…")):
            advance(store, s.code, sandbox)
        version, state = store.read(s.code)
    st.title(t("Your case", "ನಿಮ್ಮ ಪ್ರಕರಣ"))
    work, rail = st.columns([1.8, 1], gap="large")
    with work:
        review_case(store, sandbox, version, state)
    with rail.container(key="caseRail"):
        st.subheader(t("Case file", "ಪ್ರಕರಣದ ಕಡತ"))
        case_file(store, version, state)


def review_case(store, sandbox, version, state):
    seen = state["seen"]
    question = t(*next_question(state))
    intake = seen.get("intake", {})
    family_correction = state["phase"] == "needs_review" and intake.get("concerns") == ["reported_owner_name"]
    heading = t("Check the family’s answer", "ಕುಟುಂಬ ತಿಳಿಸಿದ ಹೆಸರು ಪರಿಶೀಲಿಸಿ") if family_correction else t(*PHASE[state["phase"]])
    with st.container(key="workStatus"):
        st.subheader(heading)
        st.write(question)
        browser_voice(target="next_step", lang=t("en-IN", "kn-IN"), prompt=question, listen_only=True,
                      listen=t("Listen to the next step", "ಮುಂದಿನ ಹಂತವನ್ನು ಕೇಳಿ"),
                      fallback=t("Read the next step above.", "ಮೇಲಿನ ಮುಂದಿನ ಹಂತ ಓದಿ."), key="listen_next")
    if seen.get("receipt"):
        st.caption(t("Simulation receipt", "ಡೆಮೊ ಸ್ವೀಕೃತಿ"))
        st.code(seen["receipt"])
    for reason in intake.get("missing", []):
        st.write(t("Still needed · ", "ಬೇಕಾದ ವಿವರ · ") + t(*MISSING[reason]))
    for reason in intake.get("concerns", []):
        st.write("• " + t(*CONCERNS[reason]))
    st.subheader(t("Compare the sources", "ಮಾಹಿತಿಯ ಮೂಲಗಳನ್ನು ಹೋಲಿಸಿ"))
    case_sources(state, t)
    for note in source_notes(state["case"]):
        st.caption(t(*note))
    if family_correction:
        owner = state["case"]["deceased_name"]
        corrected = st.text_input(t("Correct the family’s name for the owner", "ಕುಟುಂಬ ತಿಳಿಸಿದ ಮಾಲೀಕರ ಹೆಸರನ್ನು ತಿದ್ದಿ"),
                                  value=owner, max_chars=180, key=f"family_name_{version}")
        st.caption(t("Only the family’s draft answer will change. Both document entries stay as entered.",
                     "ಕುಟುಂಬ ತಿಳಿಸಿದ ಕರಡು ಹೆಸರು ಮಾತ್ರ ಬದಲಾಗುತ್ತದೆ. ದಾಖಲೆಯ ಎರಡೂ ನಮೂದುಗಳು ಹಾಗೆಯೇ ಇರುತ್ತವೆ."))
        if st.button(t("Save corrected name", "ತಿದ್ದಿದ ಹೆಸರು ಉಳಿಸಿ"), type="primary",
                     disabled=not corrected.strip() or corrected.strip() == owner, key=f"fix_name_{version}"):
            revise(store, s.code, version, state["case"] | {"deceased_name": corrected.strip()})
            st.rerun()
    if state["phase"] == "needs_review" and "document_names" in intake["concerns"] and not evidence_to_check(state["case"]):
        if st.button(t("I checked the originals. Save this difference for review.",
                       "ಮೂಲ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿದ್ದೇನೆ. ವ್ಯತ್ಯಾಸವನ್ನು ಪರಿಶೀಲನೆಗೆ ಉಳಿಸಿ."), key=f"difference_{version}", type="primary"):
            confirm_document_difference(store, s.code, version)
            st.rerun()
    if state["phase"] == "awaiting_approval":
        st.write(t("The local simulator receives the fields below.",
                   "ಸ್ಥಳೀಯ ಡೆಮೊ ಸೇವೆಗೆ ಈ ಕೆಳಗಿನ ವಿವರಗಳನ್ನು ಕಳುಹಿಸಲಾಗುತ್ತದೆ."))
        payload = seen["packet"]["simulation_payload"]
        fields = {"parcel": ("Demo parcel", "ಡೆಮೊ ಜಮೀನು"), "operation": ("Request reference", "ವಿನಂತಿಯ ಸಂಕೇತ")}
        source_list([(fields.get(key, (key, key)), str(value)) for key, value in payload.items()], t)
        phrase = st.text_input(t("Citizen approval phrase", "ನಾಗರಿಕರ ಒಪ್ಪಿಗೆ ಪದಗುಚ್ಛ"),
                               type="password", key=f"confirm_{version}", max_chars=128)
        if st.button(t("I approve this sandbox rehearsal", "ಈ ಡೆಮೊ ವಿನಂತಿಗೆ ನನ್ನ ಒಪ್ಪಿಗೆ ಇದೆ"),
                     key=f"approve_{version}", type="primary"):
            approve(store, s.code, version, phrase)
            st.rerun()
        if st.button(t("Decline rehearsal", "ಡೆಮೊ ವಿನಂತಿಯನ್ನು ನಿರಾಕರಿಸಿ"), key=f"decline_{version}"):
            decline(store, s.code, version)
            st.rerun()
    if state["phase"] == "retry" and st.button(t("Retry saved step", "ಉಳಿಸಿದ ಹಂತವನ್ನು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ"), type="primary"):
        with st.spinner(t("Checking the saved case…", "ಉಳಿಸಿದ ಪ್ರಕರಣ ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…")):
            advance(store, s.code, sandbox)
        st.rerun()
    can_edit = not state["approved"] or state["phase"] == "sandbox_rejected"
    primary_edit = state["phase"] in {"needs_input", "declined", "sandbox_rejected"} or (
        state["phase"] == "needs_review" and bool(evidence_to_check(state["case"])))
    assisted_review = state["phase"] in {"operator_review", "unknown_record", "record_mismatch"} or (
        state["phase"] == "needs_review" and not family_correction and "document_names" not in intake.get("concerns", []))
    if can_edit and st.button(t("Correct intake", "ವಿವರ ತಿದ್ದುಪಡಿ ಮಾಡಿ"), type="primary" if primary_edit and not family_correction else "secondary"):
        start_edit(state["case"], version)
        st.rerun()
    if can_edit:
        with st.expander(t("JanAI Café handoff", "JanAI ಕೆಫೆಗೆ ಹಸ್ತಾಂತರ"), expanded=assisted_review):
            st.write(t("With the citizen, review the reason above, record the next question, then give them their resume code.",
                       "ನಾಗರಿಕರೊಂದಿಗೆ ವಿವರ ಪರಿಶೀಲಿಸಿ, ಮುಂದಿನ ಪ್ರಶ್ನೆಯನ್ನು ದಾಖಲಿಸಿ ಮತ್ತು ಅವರಿಗೆ ಸಂಕೇತ ನೀಡಿ."))
            note = st.text_input(t("Next question for the reviewer", "ಪರಿಶೀಲಕರಿಗೆ ಮುಂದಿನ ಪ್ರಶ್ನೆ"),
                                 value=state.get("handoff", ""), max_chars=180, key=f"note_{version}")
            contact = st.text_input(t("Who will review this? (if agreed)", "ಯಾರು ಪರಿಶೀಲಿಸುತ್ತಾರೆ? (ಒಪ್ಪಿದ್ದರೆ)"),
                                    value=state.get("handoff_contact", ""), max_chars=180, key=f"contact_{version}")
            action = st.text_input(t("Agreed next step or item to bring", "ಒಪ್ಪಿದ ಮುಂದಿನ ಹಂತ ಅಥವಾ ತರಬೇಕಾದ ದಾಖಲೆ"),
                                   value=state.get("handoff_action", ""), max_chars=180, key=f"action_{version}")
            if s.pop("handoff_saved", False):
                st.success(t("Handoff note saved.", "ಹಸ್ತಾಂತರ ಟಿಪ್ಪಣಿ ಉಳಿಸಲಾಗಿದೆ."))
            if st.button(t("Save handoff", "ಹಸ್ತಾಂತರ ಉಳಿಸಿ"), key=f"handoff_{version}",
                         type="primary" if assisted_review else "secondary"):
                state["handoff"] = clean(note)
                state["handoff_contact"] = clean(contact)
                state["handoff_action"] = clean(action)
                state["history"] = (state["history"] + ["handoff_updated"])[-60:]
                store.save(s.code, version, state)
                s.handoff_saved = True
                st.rerun()


def case_file(store, version, state):
    seen = state["seen"]
    with st.expander(t("Private resume code", "ಖಾಸಗಿ ಪ್ರಕರಣ ಸಂಕೇತ")):
        st.write(t("This code opens the case for review and editing. Keep the citizen's approval phrase separate.",
                   "ಈ ಸಂಕೇತದಿಂದ ಪ್ರಕರಣವನ್ನು ಪರಿಶೀಲಿಸಬಹುದು ಹಾಗೂ ತಿದ್ದಬಹುದು. ಒಪ್ಪಿಗೆ ಪದಗುಚ್ಛವನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ಇಡಿ."))
        st.code(s.code)
    with st.expander(t("Review saved details", "ಉಳಿಸಿದ ವಿವರ ಪರಿಶೀಲಿಸಿ")):
        st.json(state["case"], expanded=False)
        if seen.get("record"):
            st.write(t("Synthetic register entry", "ಡೆಮೊ ದಾಖಲೆಯ ವಿವರ"))
            st.json(seen["record"], expanded=False)
    with st.expander(t("Steps taken", "ಪೂರ್ಣಗೊಂಡ ಹಂತಗಳು")):
        for step in state["history"]:
            if step.startswith("failed_"):
                st.text(t("Step could not finish · ", "ಹಂತ ಪೂರ್ಣಗೊಂಡಿಲ್ಲ · ") +
                        t(*STEPS.get(step[7:], (step[7:], step[7:]))))
            else:
                st.text(t(*STEPS.get(step, (step, step))))
    st.download_button(t("Printable private summary", "ಮುದ್ರಿಸಬಹುದಾದ ಖಾಸಗಿ ಸಾರಾಂಶ"), packet(state),
                       "nelamitra-summary.html", "text/html", on_click="ignore",
                       type="primary" if state["phase"] == "complete" else "secondary")
    st.download_button(t("Export private case JSON", "ಖಾಸಗಿ ಪ್ರಕರಣ JSON ಡೌನ್‌ಲೋಡ್"),
                       json.dumps(state["case"], ensure_ascii=False, indent=2), "nelamitra-case.json", "application/json", on_click="ignore")
    with st.expander(t("Delete saved case", "ಉಳಿಸಿದ ಪ್ರಕರಣ ಅಳಿಸಿ")):
        confirm = st.checkbox(t("Permanently delete this saved case", "ಈ ಪ್ರಕರಣವನ್ನು ಶಾಶ್ವತವಾಗಿ ಅಳಿಸಿ"), key=f"del_{version}")
        if st.button(t("Confirm deletion", "ಅಳಿಸುವುದನ್ನು ಖಚಿತಪಡಿಸಿ"), disabled=not confirm, key=f"erase_{version}"):
            store.delete(s.code, version)
            lock()


def main():
    store, sandbox = services(os.getenv("NELAMITRA_DATA_DIR", "data"))
    active = "code" in s or s.get("editing")
    with st.container(key="trust"):
        info, actions = st.columns([3, 1], vertical_alignment="center") if active else (st.container(), None)
        notice = t("Local prototype · Fictional cases only. No government filing.",
                   "ಸ್ಥಳೀಯ ಮಾದರಿ · ಕಾಲ್ಪನಿಕ ಪ್ರಕರಣಗಳಿಗೆ ಮಾತ್ರ. ಸರ್ಕಾರಿ ಅರ್ಜಿ ಸಲ್ಲಿಸುವುದಿಲ್ಲ.")
        info.html(f'<p class="trust-text">{notice}</p>')
        if active and actions.button(t("Lock and clear this screen", "ಈ ಪರದೆಯನ್ನು ಲಾಕ್ ಮಾಡಿ"), key="lock"):
            lock()
    if active:
        if s.get("editing"):
            interview(store)
            if "code" in s and st.button(t("Return to saved case", "ಉಳಿಸಿದ ಪ್ರಕರಣಕ್ಕೆ ಹಿಂತಿರುಗಿ")):
                s.editing = False
                st.rerun()
        else:
            dashboard(store, sandbox)
        return
    with st.container(key="homeLead"):
        lead, plate = st.columns([1.05, 1], gap="large", vertical_alignment="center")
        with lead:
            home_header(t)
            with st.container(horizontal=True):
                if st.button(t("Start a case", "ಪ್ರಕರಣ ಪ್ರಾರಂಭಿಸಿ"), type="primary", icon=":material/mic:"):
                    start_edit({})
                    st.rerun()
                with st.popover(t("Resume a case", "ಪ್ರಕರಣ ಮುಂದುವರಿಸಿ")):
                    code = st.text_input(t("Private code", "ಖಾಸಗಿ ಸಂಕೇತ"), type="password")
                    if st.button(t("Unlock case", "ಪ್ರಕರಣ ತೆರೆಯಿರಿ")):
                        try:
                            store.read(code.strip())
                        except AccessError:
                            st.error(t("Check the private resume code and try again.", "ಖಾಸಗಿ ಪ್ರಕರಣ ಸಂಕೇತ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."))
                        else:
                            s.code = code.strip()
                            st.rerun()
        with plate.container(key="atlas"):
            st.image(Path(__file__).parent / "nelamitra" / "survey.webp",
                     caption=t("Illustrated land parcels · Fictional landscape", "ಜಮೀನಿನ ತುಂಡುಗಳ ಚಿತ್ರ · ಕಾಲ್ಪನಿಕ ಭೂದೃಶ್ಯ"),
                     alt=t("Survey illustration of farms, with one field outlined in blue.", "ಜಮೀನಿನ ನಕ್ಷೆಯ ಚಿತ್ರದಲ್ಲಿ ಒಂದು ಹೊಲವನ್ನು ನೀಲಿ ರೇಖೆಯಿಂದ ಗುರುತಿಸಲಾಗಿದೆ."),
                     width="stretch")
    with st.container(key="secondaryRoutes"):
        demo, assistance = st.columns([1.25, 1], gap="large")
    with demo:
        st.subheader(t("Try a fictional case", "ಕಾಲ್ಪನಿಕ ಪ್ರಕರಣ ಪ್ರಯತ್ನಿಸಿ"))
        scenarios = {"matching": t("Matching names", "ಹೊಂದುವ ಹೆಸರುಗಳು"), "spoken": t("Misheard family name", "ತಪ್ಪಾಗಿ ಕೇಳಿಸಿಕೊಂಡ ಹೆಸರು"),
                     "documents": t("Conflicting documents", "ದಾಖಲೆಗಳಲ್ಲಿ ವ್ಯತ್ಯಾಸ")}
        scenario = st.selectbox(t("Choose a fictional case", "ಕಾಲ್ಪನಿಕ ಪ್ರಕರಣ ಆರಿಸಿ"), list(scenarios),
                                format_func=scenarios.get, key="scenario_" + t("en", "kn"))
        if st.button(t("Try the sample family", "ಮಾದರಿ ಕುಟುಂಬ ಬಳಸಿ"), icon=":material/folder_open:"):
            start_edit(sample_case(scenario, t))
            st.rerun()
    with assistance:
        st.subheader(t("JanAI Café assistance", "JanAI ಕೆಫೆ ಸಹಾಯ"))
        st.write(t("An operator can help the family enter its answers and prepare a handoff.",
                   "ಕುಟುಂಬದ ಉತ್ತರಗಳನ್ನು ದಾಖಲಿಸಲು ಮತ್ತು ಪರಿಶೀಲನೆಗೆ ಸಿದ್ಧಪಡಿಸಲು ನಿರ್ವಾಹಕರು ಸಹಾಯ ಮಾಡಬಹುದು."))
        with st.expander("JanAI Café · " + t("Assist a citizen", "ನಾಗರಿಕರಿಗೆ ಸಹಾಯ ಮಾಡಿ")):
            st.write(t("Ask the citizen to check each answer and personally approve the rehearsal. Give them the code and lock the screen after the visit.",
                       "ಪ್ರತಿ ಉತ್ತರವನ್ನು ನಾಗರಿಕರು ಪರಿಶೀಲಿಸಿ ಡೆಮೊಗೆ ಖುದ್ದಾಗಿ ಒಪ್ಪಿಗೆ ನೀಡಲಿ. ಅವರಿಗೆ ಸಂಕೇತ ನೀಡಿ ನಂತರ ಪರದೆಯನ್ನು ಲಾಕ್ ಮಾಡಿ."))
            uploaded = st.file_uploader(t("Import a private case JSON", "ಪ್ರಕರಣ JSON ಆಯ್ಕೆ ಮಾಡಿ"), type=["json"])
            agreed = st.checkbox(t("Citizen requested assistance", "ನಾಗರಿಕರು ಸಹಾಯ ಕೋರಿದ್ದಾರೆ"))
            if st.button(t("Open assisted interview", "ಸಹಾಯದ ಸಂದರ್ಶನ ತೆರೆಯಿರಿ"), disabled=not agreed):
                start_edit(parse_file(uploaded.getvalue()) if uploaded else {})
                s.assisted = True
                st.rerun()


try:
    main()
except AccessError:
    st.error(t("Check the private resume code and try again.", "ಖಾಸಗಿ ಪ್ರಕರಣ ಸಂಕೇತ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."))
except Conflict as err:
    st.error(t(str(err), "ಉಳಿಸಿದ ಪ್ರಕರಣ ಬದಲಾಗಿದೆ. ಇತ್ತೀಚಿನ ವಿವರ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."))
except InputError as err:
    message = str(err)
    kannada = {
        "Choose a private approval phrase between 10 and 128 characters.": "10 ರಿಂದ 128 ಅಕ್ಷರಗಳ ಖಾಸಗಿ ಒಪ್ಪಿಗೆ ಪದಗುಚ್ಛ ಆರಿಸಿ.",
        "Check the citizen approval phrase.": "ನಾಗರಿಕರ ಒಪ್ಪಿಗೆ ಪದಗುಚ್ಛವನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "Dictation failed. Retry or type the answer.": "ಧ್ವನಿ ಗುರುತಿಸಲಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಉತ್ತರ ಟೈಪ್ ಮಾಡಿ.",
        "Lyzr could not read this story. Use local suggestions or type the fields.": "Lyzr ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ. ಸ್ಥಳೀಯ ಸಲಹೆ ಬಳಸಿ ಅಥವಾ ವಿವರ ಟೈಪ್ ಮಾಡಿ.",
    }
    st.error(t(message, kannada.get(message, "ನಮೂದಿಸಿದ ವಿವರ ಪರಿಶೀಲಿಸಿ. " + message)))
except (sqlite3.Error, OSError):
    st.error(t("Storage or a local service is unavailable. Try again.", "ಸ್ಥಳೀಯ ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."))
