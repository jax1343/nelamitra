"""Run with python -m streamlit run app.py."""
import json
import os
import sqlite3
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import declare_component

from nelamitra.cases import InputError, clean, parse_file
from nelamitra.family import person_form
from nelamitra.guidance import evidence, next_question
from nelamitra.packet import packet
from nelamitra.sandbox import Sandbox
from nelamitra.speech import transcribe
from nelamitra.store import AccessError, Conflict, Store
from nelamitra.story import suggestions
from nelamitra.workflow import advance, approve, confirm_document_difference, decline, new_state, revise


st.set_page_config(page_title="Nelamitra · ನೆಲಮಿತ್ರ", page_icon="🌾", layout="centered")
s = st.session_state
browser_voice = declare_component("voice_answer", path=str(Path(__file__).parent / "nelamitra/browser_voice"))
lang = st.selectbox("ಭಾಷೆ / Language", ["ಕನ್ನಡ", "English"], key="language")


def t(en, kn):
    return kn if lang == "ಕನ್ನಡ" else en


@st.cache_resource
def services(path):
    return Store(path), Sandbox(path)


def lock():
    s.clear()
    st.rerun()


def start_edit(raw, version=None):
    s.edit = raw
    s.edit_version = version
    s.editing = True
    for key in list(s):
        if key.startswith("input_") or key in ("voice_text", "voice_audio", "voice_consent", "proposed", "proposal_story"):
            del s[key]


def interview(store):
    raw = s.edit
    land = raw.get("land", {})
    names = raw.get("names_on_documents", {})
    labels = {"owner": t("Owner name", "ಮಾಲೀಕರ ಹೆಸರು"), "village": t("Village", "ಗ್ರಾಮ"),
              "survey": t("Survey number", "ಸರ್ವೆ ಸಂಖ್ಯೆ"), "rtc": t("Name on RTC", "ಪಹಣಿಯಲ್ಲಿರುವ ಹೆಸರು"),
              "dc": t("Name on death certificate", "ಮರಣ ಪ್ರಮಾಣಪತ್ರದಲ್ಲಿರುವ ಹೆಸರು")}
    initial = [raw.get("deceased_name", ""), land.get("village", ""), land.get("survey_number", ""),
               names.get("rtc", ""), names.get("death_certificate", "")]
    for key, value in zip(labels, initial):
        s.setdefault("input_" + key, value)
    st.subheader(t("Tell us about the land", "ಜಮೀನಿನ ವಿವರ ನೀಡಿ"))
    with st.expander(t("Speak an answer", "ಮಾತಿನ ಮೂಲಕ ಉತ್ತರಿಸಿ"), expanded=True):
        targets = {"story": t("Describe the whole case", "ಪ್ರಕರಣದ ವಿವರ ಹೇಳಿ"), **labels}
        target = st.selectbox(t("What would you like to say?", "ನೀವು ಏನು ಹೇಳಲು ಬಯಸುತ್ತೀರಿ?"), list(targets), format_func=targets.get)
        voice = browser_voice(target=target, lang=t("en-IN", "kn-IN"), prompt=targets[target],
            listen=t("Hear the field name", "ವಿವರದ ಹೆಸರನ್ನು ಕೇಳಿ"), record=t("Allow browser dictation", "ಬ್ರೌಸರ್ ಧ್ವನಿ ಸೇವೆಗೆ ಒಪ್ಪಿಗೆ ನೀಡಿ"),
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
                s.voice_text = transcribe(audio.getvalue(), t("en-IN", "kn-IN"), consent=consent,
                                          limit=1500 if target == "story" else 180)
            if "voice_text" in s:
                st.text_input(t("Check transcript", "ಪಠ್ಯ ಪರಿಶೀಲಿಸಿ"), key="voice_text",
                              max_chars=1500 if s.voice_target == "story" else 180)
                if st.button(t("Use answer", "ಉತ್ತರ ಬಳಸಿ") + " · " + targets[s.voice_target]):
                    s["input_" + s.voice_target] = s.pop("voice_text")
    story = st.text_area(t("Describe your fictional case", "ನಿಮ್ಮ ಕಾಲ್ಪನಿಕ ಪ್ರಕರಣದ ವಿವರ ತಿಳಿಸಿ"), key="input_story",
                         max_chars=1500, placeholder=t("Owner: Demo Ravi, village: Demo Village, survey number: DEMO-45",
                         "ಮಾಲೀಕರ ಹೆಸರು: ಡೆಮೊ ರವಿ, ಗ್ರಾಮ: ಮಾದರಿ ಗ್ರಾಮ, ಸರ್ವೆ ಸಂಖ್ಯೆ: DEMO-46"))
    remote = False
    if os.getenv("LYZR_API_KEY") and os.getenv("LYZR_AGENT_ID"):
        remote = st.checkbox(t("Send this fictional story to Lyzr for AI suggestions",
                               "AI ಸಲಹೆಗಳಿಗಾಗಿ ಈ ಕಾಲ್ಪನಿಕ ವಿವರಣೆಯನ್ನು Lyzr ಗೆ ಕಳುಹಿಸಿ"), key="input_lyzr")
    if st.button(t("Suggest fields", "ವಿವರಗಳನ್ನು ಸೂಚಿಸಿ"), disabled=not story.strip()):
        s.pop("proposed", None)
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
    values = {k: st.text_input(label, key="input_" + k, max_chars=180) for k, label in labels.items()}
    extra_land = {}
    with st.expander(t("Other land details", "ಜಮೀನಿನ ಇತರ ವಿವರ")):
        for k, label in [("taluk", t("Taluk", "ತಾಲ್ಲೂಕು")), ("district", t("District", "ಜಿಲ್ಲೆ")),
                         ("extent", t("Extent as written on the RTC", "ಪಹಣಿಯಲ್ಲಿರುವ ವಿಸ್ತೀರ್ಣ"))]:
            extra_land[k] = st.text_input(label, land.get(k, ""), key="input_" + k, max_chars=180)
    yn = {None: t("Choose", "ಆಯ್ಕೆ ಮಾಡಿ"), False: t("No", "ಇಲ್ಲ"), True: t("Yes", "ಹೌದು")}
    answers = {}
    for key, label in [("has_will", t("Is there a will?", "ಉಯಿಲು ಇದೆಯೇ?")),
                       ("dispute", t("Does anyone dispute this case?", "ಈ ಪ್ರಕರಣದ ಬಗ್ಗೆ ಆಕ್ಷೇಪಣೆ ಇದೆಯೇ?"))]:
        answers[key] = st.selectbox(label, list(yn), index=list(yn).index(raw.get(key)),
                                    format_func=yn.get, key="input_" + key)
    with st.expander(t("Family and document inventory", "ಕುಟುಂಬ ಮತ್ತು ದಾಖಲೆಗಳ ವಿವರ")):
        docs = raw.get("documents", {}).copy()
        for key, label in [("rtc", t("I have the RTC", "ನನ್ನ ಬಳಿ ಪಹಣಿ ಇದೆ")),
                           ("death_certificate", t("I have the death certificate", "ನನ್ನ ಬಳಿ ಮರಣ ಪ್ರಮಾಣಪತ್ರ ಇದೆ"))]:
            docs[key] = st.checkbox(label, value=docs.get(key, False), key="input_doc_" + key)
        if raw.get("children") or raw.get("spouses"):
            st.json({"children": raw.get("children", []), "spouses": raw.get("spouses", [])})
        children = list(raw.get("children", []))
        count = st.number_input(t("Additional children", "ಸೇರಿಸಬೇಕಾದ ಮಕ್ಕಳ ಸಂಖ್ಯೆ"), 0,
                                20 - len(children), 0, key="input_count") if len(children) < 20 else 0
        for idx in range(count):
            children.append(person_form(f"input_child{idx}_", t("Child", "ಮಗು") + f" {idx+1}", True))
        spouse = st.text_input(t("Additional spouse name (optional)", "ಸಂಗಾತಿಯ ಹೆಸರು (ಐಚ್ಛಿಕ)"),
                               key="input_spouse", max_chars=180)
    phrase = ""
    if "code" not in s:
        phrase = st.text_input(t("Citizen chooses a private approval phrase (10 or more characters)",
                                 "ನಾಗರಿಕರು ಖಾಸಗಿ ಒಪ್ಪಿಗೆ ಪದಗುಚ್ಛ ಆರಿಸಿ (ಕನಿಷ್ಠ 10 ಅಕ್ಷರಗಳು)"),
                               type="password", key="input_enrol", max_chars=128)
    consent = st.checkbox(t("Save these fictional details and check the survey in the local demo register",
                            "ಈ ಕಾಲ್ಪನಿಕ ವಿವರಗಳನ್ನು ಉಳಿಸಿ ಮತ್ತು ಸ್ಥಳೀಯ ಡೆಮೊ ಪಟ್ಟಿಯಲ್ಲಿ ಸರ್ವೆ ಸಂಖ್ಯೆಯನ್ನು ಪರಿಶೀಲಿಸಿ"),
                          key="input_consent")
    if st.button(t("Save and continue", "ಉಳಿಸಿ ಮತ್ತು ಮುಂದುವರಿಸಿ"), type="primary", disabled=not consent):
        case = dict(raw, deceased_name=values["owner"], land=land | extra_land | dict(village=values["village"],
                    survey_number=values["survey"]), names_on_documents={"rtc": values["rtc"],
                    "death_certificate": values["dc"]}, children=children, documents=docs)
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
REASONS = {"owner": ("Owner name", "ಮಾಲೀಕರ ಹೆಸರು"), "village": ("Village", "ಗ್ರಾಮ"),
           "rtc": ("Name on RTC", "ಪಹಣಿಯಲ್ಲಿರುವ ಹೆಸರು"), "dc": ("Name on death certificate", "ಮರಣ ಪ್ರಮಾಣಪತ್ರದಲ್ಲಿರುವ ಹೆಸರು"),
           "survey": ("Survey number", "ಸರ್ವೆ ಸಂಖ್ಯೆ"), "has_will": ("Will", "ಉಯಿಲು"),
           "dispute": ("Family dispute", "ಕುಟುಂಬದ ಆಕ್ಷೇಪಣೆ"),
           "document_names": ("Names on documents differ", "ದಾಖಲೆಗಳಲ್ಲಿ ಹೆಸರು ಬೇರೆ ಇದೆ")}


def dashboard(store, sandbox):
    version, state = store.read(s.code)
    if state["phase"] == "working":
        advance(store, s.code, sandbox)
        version, state = store.read(s.code)
    st.subheader(t(*PHASE[state["phase"]]))
    seen = state["seen"]
    question = t(*next_question(state))
    st.write(question)
    browser_voice(target="next_step", lang=t("en-IN", "kn-IN"), prompt=question, listen_only=True,
                  listen=t("Listen to the next step", "ಮುಂದಿನ ಹಂತವನ್ನು ಕೇಳಿ"), key="listen_next")
    for label, value in evidence(state):
        st.text(f"{t(*label)} · {value}")
    for reason in seen["intake"]["missing"] + seen["intake"]["concerns"]:
        st.write("• " + t(*REASONS[reason]))
    if state["phase"] == "needs_review" and "document_names" in seen["intake"]["concerns"]:
        if st.button(t("I checked the originals. Save this difference for review.",
                       "ಮೂಲ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿದ್ದೇನೆ. ವ್ಯತ್ಯಾಸವನ್ನು ಪರಿಶೀಲನೆಗೆ ಉಳಿಸಿ."), key=f"difference_{version}"):
            confirm_document_difference(store, s.code, version)
            st.rerun()
    with st.expander(t("Private resume code", "ಖಾಸಗಿ ಪ್ರಕರಣ ಸಂಕೇತ")):
        st.write(t("This code opens the case for review and editing. Keep the citizen's approval phrase separate.",
                   "ಈ ಸಂಕೇತದಿಂದ ಪ್ರಕರಣವನ್ನು ಪರಿಶೀಲಿಸಬಹುದು ಹಾಗೂ ತಿದ್ದಬಹುದು. ಒಪ್ಪಿಗೆ ಪದಗುಚ್ಛವನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ಇಡಿ."))
        st.code(s.code)
    with st.expander(t("Review saved details", "ಉಳಿಸಿದ ವಿವರ ಪರಿಶೀಲಿಸಿ"),
                     expanded=state["phase"] == "awaiting_approval"):
        st.json(state["case"])
        if seen.get("record"):
            st.write(t("Synthetic register entry", "ಡೆಮೊ ದಾಖಲೆಯ ವಿವರ"))
            st.json(seen["record"])
    if state["phase"] == "awaiting_approval":
        st.write(t("The local simulator receives the fields below.",
                   "ಸ್ಥಳೀಯ ಡೆಮೊ ಸೇವೆಗೆ ಈ ಕೆಳಗಿನ ವಿವರಗಳನ್ನು ಕಳುಹಿಸಲಾಗುತ್ತದೆ."))
        st.json(seen["packet"]["simulation_payload"])
        phrase = st.text_input(t("Citizen approval phrase", "ನಾಗರಿಕರ ಒಪ್ಪಿಗೆ ಪದಗುಚ್ಛ"),
                               type="password", key=f"confirm_{version}", max_chars=128)
        if st.button(t("I approve this sandbox rehearsal", "ಈ ಡೆಮೊ ವಿನಂತಿಗೆ ನನ್ನ ಒಪ್ಪಿಗೆ ಇದೆ"),
                     key=f"approve_{version}", type="primary"):
            approve(store, s.code, version, phrase)
            st.rerun()
        if st.button(t("Decline rehearsal", "ಡೆಮೊ ವಿನಂತಿಯನ್ನು ನಿರಾಕರಿಸಿ"), key=f"decline_{version}"):
            decline(store, s.code, version)
            st.rerun()
    if state["phase"] == "retry" and st.button(t("Retry saved step", "ಉಳಿಸಿದ ಹಂತವನ್ನು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ")):
        advance(store, s.code, sandbox)
        st.rerun()
    if seen.get("receipt"):
        st.code(seen["receipt"])
    can_edit = not state["approved"] or state["phase"] == "sandbox_rejected"
    if can_edit and st.button(t("Correct intake", "ವಿವರ ತಿದ್ದುಪಡಿ ಮಾಡಿ")):
        start_edit(state["case"], version)
        st.rerun()
    if can_edit:
        with st.expander(t("Café operator handoff", "ಕೆಫೆ ನಿರ್ವಾಹಕರಿಗೆ ಹಸ್ತಾಂತರ")):
            st.write(t("With the citizen, review the reason above, record the next question, then give them their resume code.",
                       "ನಾಗರಿಕರೊಂದಿಗೆ ವಿವರ ಪರಿಶೀಲಿಸಿ, ಮುಂದಿನ ಪ್ರಶ್ನೆಯನ್ನು ದಾಖಲಿಸಿ ಮತ್ತು ಅವರಿಗೆ ಸಂಕೇತ ನೀಡಿ."))
            note = st.text_input(t("Next question for the reviewer", "ಪರಿಶೀಲಕರಿಗೆ ಮುಂದಿನ ಪ್ರಶ್ನೆ"),
                                 value=state.get("handoff", ""), max_chars=180, key=f"note_{version}")
            if st.button(t("Save handoff", "ಹಸ್ತಾಂತರ ಉಳಿಸಿ"), key=f"handoff_{version}"):
                state["handoff"] = clean(note)
                state["history"] = (state["history"] + ["handoff_updated"])[-60:]
                store.save(s.code, version, state)
                st.rerun()
    with st.expander(t("Steps taken", "ಪೂರ್ಣಗೊಂಡ ಹಂತಗಳು")):
        for step in state["history"]:
            st.text(step)
    st.download_button(t("Printable private summary", "ಮುದ್ರಿಸಬಹುದಾದ ಖಾಸಗಿ ಸಾರಾಂಶ"), packet(state),
                       "nelamitra-summary.html", "text/html")
    st.download_button(t("Export private case JSON", "ಖಾಸಗಿ ಪ್ರಕರಣ JSON ಡೌನ್‌ಲೋಡ್"),
                       json.dumps(state["case"], ensure_ascii=False, indent=2), "nelamitra-case.json", "application/json")
    with st.expander(t("Delete saved case", "ಉಳಿಸಿದ ಪ್ರಕರಣ ಅಳಿಸಿ")):
        confirm = st.checkbox(t("Permanently delete this saved case", "ಈ ಪ್ರಕರಣವನ್ನು ಶಾಶ್ವತವಾಗಿ ಅಳಿಸಿ"), key=f"del_{version}")
        if st.button(t("Confirm deletion", "ಅಳಿಸುವುದನ್ನು ಖಚಿತಪಡಿಸಿ"), disabled=not confirm, key=f"erase_{version}"):
            store.delete(s.code, version)
            lock()


def main():
    store, sandbox = services(os.getenv("NELAMITRA_DATA_DIR", "data"))
    st.title("Nelamitra · ನೆಲಮಿತ್ರ")
    st.caption(t("Inheritance case preparation · Synthetic demo only. No government filing.",
                 "ವಾರಸತ್ವ ಪ್ರಕರಣ ಸಿದ್ಧತೆ · ಕಾಲ್ಪನಿಕ ಡೆಮೊ ಮಾತ್ರ. ಸರ್ಕಾರಿ ಅರ್ಜಿ ಸಲ್ಲಿಸುವುದಿಲ್ಲ."))
    if "code" in s or s.get("editing"):
        if st.button(t("Lock and clear this screen", "ಈ ಪರದೆಯನ್ನು ಲಾಕ್ ಮಾಡಿ"), key="lock"):
            lock()
        if s.get("editing"):
            interview(store)
            if "code" in s and st.button(t("Return to saved case", "ಉಳಿಸಿದ ಪ್ರಕರಣಕ್ಕೆ ಹಿಂತಿರುಗಿ")):
                s.editing = False
                st.rerun()
        else:
            dashboard(store, sandbox)
        return
    st.write(t("Use fictional details. Save the private resume code before leaving the case.",
               "ಕಾಲ್ಪನಿಕ ವಿವರ ಬಳಸಿ. ಹೊರಡುವ ಮೊದಲು ಖಾಸಗಿ ಸಂಕೇತವನ್ನು ಉಳಿಸಿ."))
    if st.button(t("Start a case", "ಪ್ರಕರಣ ಪ್ರಾರಂಭಿಸಿ"), type="primary"):
        start_edit({})
        st.rerun()
    if st.button(t("Try the sample family", "ಮಾದರಿ ಕುಟುಂಬ ಬಳಸಿ")):
        filename = t("case_male_clean.json", "case_kannada.json")
        start_edit(parse_file((Path(__file__).parent / "samples" / filename).read_bytes()))
        st.rerun()
    with st.expander(t("Resume a case", "ಪ್ರಕರಣ ಮುಂದುವರಿಸಿ")):
        code = st.text_input(t("Private code", "ಖಾಸಗಿ ಸಂಕೇತ"), type="password")
        if st.button(t("Unlock case", "ಪ್ರಕರಣ ತೆರೆಯಿರಿ")):
            store.read(code.strip())
            s.code = code.strip()
            st.rerun()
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
except (AccessError, Conflict, InputError) as err:
    st.error(str(err))
except (sqlite3.Error, OSError):
    st.error(t("Storage or a local service is unavailable. Try again.", "ಸ್ಥಳೀಯ ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."))
