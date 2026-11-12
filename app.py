"""NelaMitra web app (Streamlit). Run:  streamlit run app.py

All legal logic lives in the tested core (nelamitra/). This file only collects answers and shows results.
Kannada strings are first drafts - to be reviewed by a native speaker before any demo.
"""
import datetime as dt
import json
import tempfile
from pathlib import Path

import streamlit as st

from nelamitra import llm, speech
from nelamitra.checklist import BASE_DOCS
from nelamitra.models import Case, Person
from nelamitra.orchestrator import run_case

st.set_page_config(page_title="NelaMitra ನೆಲಮಿತ್ರ", page_icon="🌾", layout="centered")
st.title("NelaMitra · ನೆಲಮಿತ್ರ")
st.caption("Pauti khata case-readiness assistant · ಪೌತಿ ಖಾತೆ ಸಹಾಯಕ — prototype v0.1. "
           "Not legal advice. Filing happens through official channels.")

if "rtc" not in st.session_state:
    st.session_state.rtc = {}

tab_intake, tab_family, tab_result, tab_operator = st.tabs(
    ["1 · Land record ಪಹಣಿ", "2 · Family ಕುಟುಂಬ", "3 · Result ಫಲಿತಾಂಶ", "Operator mode"])

# ------------------------------------------------------------------ 1. intake
with tab_intake:
    st.subheader("Upload the RTC (pahani) · ಪಹಣಿ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ")
    up = st.file_uploader("i-RTC PDF from Bhoomi", type=["pdf"])
    if up is not None and st.button("Read fields with AI (needs API key)"):
        try:
            st.session_state.rtc = llm.extract_rtc_fields(up.getvalue())
            st.success("Fields read. Please check EVERY field below before continuing.")
        except Exception as e:  # noqa: BLE001 - show any API problem to the operator
            st.warning(f"Automatic reading not available ({e}). Please type the fields.")
    r = st.session_state.rtc
    st.markdown("**Confirm each field · ಪ್ರತಿ ವಿವರವನ್ನು ಖಚಿತಪಡಿಸಿ**")
    owner_rtc = st.text_input("Owner name as on RTC", r.get("owner_name") or "")
    survey = st.text_input("Survey number (e.g. 45/2A)", r.get("survey_number") or "")
    c1, c2, c3 = st.columns(3)
    village = c1.text_input("Village", r.get("village") or "")
    taluk = c2.text_input("Taluk", r.get("taluk") or "")
    district = c3.text_input("District", r.get("district") or "")
    e1, e2, e3 = st.columns(3)
    acres = e1.number_input("Acres", 0, 10000, int(r.get("extent_acres") or 0))
    guntas = e2.number_input("Guntas (0-39)", 0, 39, int(r.get("extent_guntas") or 0))
    annas = e3.number_input("Annas (0-15)", 0, 15, int(r.get("extent_annas") or 0))
    owner_dc = st.text_input("Owner name as on death certificate", "")

# ------------------------------------------------------------------ 2. family interview
def person_form(prefix: str, label: str, allow_children: bool) -> dict:
    name = st.text_input(f"{label} name · ಹೆಸರು", key=prefix + "n")
    g = st.radio("Gender", ["M", "F"], horizontal=True, key=prefix + "g",
                 format_func=lambda x: "Male ಪುರುಷ" if x == "M" else "Female ಮಹಿಳೆ")
    alive = st.checkbox("Alive when the owner died · ಆಗ ಜೀವಂತ", True, key=prefix + "a")
    d = {"name": name, "gender": g, "alive_at_death": alive,
         "minor": st.checkbox("Minor (under 18)", key=prefix + "m"),
         "died_after": st.checkbox("Has died since", key=prefix + "d") if alive else False}
    if not alive and allow_children:
        sp = st.text_input("Their spouse's name (if alive when the owner died)", key=prefix + "sp")
        if sp:
            d["spouse"] = {"name": sp, "gender": "F" if g == "M" else "M", "alive_at_death": True}
        n = st.number_input("How many children did they have?", 0, 15, 0, key=prefix + "k")
        d["children"] = []
        for j in range(int(n)):
            st.markdown(f"*Child {j + 1} of {name or label}*")
            d["children"].append(person_form(f"{prefix}c{j}_", "Grandchild", False))
    return d


with tab_family:
    st.subheader("About the owner · ಭೂಮಾಲೀಕರ ವಿವರ")
    deceased = st.text_input("Full name of the owner who died · ನಿಧನರಾದವರ ಹೆಸರು", owner_rtc)
    dg = st.radio("Owner was", ["M", "F"], horizontal=True,
                  format_func=lambda x: "Man ಪುರುಷ" if x == "M" else "Woman ಮಹಿಳೆ")
    dod = st.date_input("Date of death · ಮರಣ ದಿನಾಂಕ", dt.date(2024, 1, 1), max_value=dt.date.today())
    religion = st.selectbox("Religion", ["hindu", "buddhist", "jain", "sikh", "muslim", "christian", "other"])
    src = st.selectbox("How did the owner get this land? · ಜಮೀನು ಹೇಗೆ ಬಂತು?",
                       ["self_acquired", "ancestral", "inherited_from_parents", "from_husband_side", "unknown"])
    will = st.checkbox("There is a will · ಉಯಿಲು ಇದೆ")
    dispute = st.checkbox("Someone in the family disagrees · ಕುಟುಂಬದಲ್ಲಿ ಆಕ್ಷೇಪಣೆ ಇದೆ")
    st.subheader("Spouse and mother · ಪತಿ/ಪತ್ನಿ ಮತ್ತು ತಾಯಿ")
    sp_name = st.text_input("Spouse's name (leave empty if none)")
    sp_alive = st.checkbox("Spouse was alive when the owner died", True)
    mother_alive = st.checkbox("Owner's mother was alive when the owner died", False) if dg == "M" else False
    mother_name = st.text_input("Mother's name") if mother_alive else ""
    st.subheader("ALL children · ಎಲ್ಲಾ ಮಕ್ಕಳು")
    st.info("List every son AND daughter, living or not. Daughters have equal rights. "
            "ಎಲ್ಲಾ ಗಂಡು ಮತ್ತು ಹೆಣ್ಣು ಮಕ್ಕಳನ್ನು ಸೇರಿಸಿ.")
    n_children = st.number_input("Number of children", 0, 20, 0)
    children = []
    for i in range(int(n_children)):
        with st.expander(f"Child {i + 1}", expanded=True):
            children.append(person_form(f"c{i}_", "Child", True))
    st.subheader("Documents you already have · ಈಗಾಗಲೇ ಇರುವ ದಾಖಲೆಗಳು")
    docs = {k: st.checkbox(n, key="doc_" + k) for k, n, _ in BASE_DOCS}
    applicant = st.text_input("Applicant's name (for the draft affidavit)")
    with st.expander("Optional: speak instead of typing (Kannada, ≤30 s, needs SARVAM_API_KEY)"):
        audio = st.file_uploader("Audio file (wav/mp3)", type=["wav", "mp3"])
        if audio is not None and st.button("Transcribe"):
            try:
                st.write(speech.transcribe(audio.getvalue(), audio.name))
            except Exception as e:  # noqa: BLE001
                st.warning(f"Speech not available: {e}")


def build_case_dict() -> dict:
    spouses = []
    if sp_name:
        spouses.append({"name": sp_name, "gender": "F" if dg == "M" else "M", "alive_at_death": sp_alive})
    return {"deceased_name": deceased, "deceased_gender": dg, "date_of_death": dod.isoformat(),
            "religion": religion, "has_will": will, "dispute": dispute, "property_source": src,
            "spouses": spouses, "mother_alive": mother_alive, "mother_name": mother_name,
            "children": children, "applicant_name": applicant, "documents": docs,
            "land": {"survey_number": survey, "village": village, "taluk": taluk, "district": district,
                     "extent": f"{acres}-{guntas}-{annas}"},
            "names_on_documents": {k: v for k, v in {"rtc": owner_rtc, "death_certificate": owner_dc}.items() if v}}


def show_result(case_dict: dict):
    try:
        case = Case.from_dict(case_dict)
    except (ValueError, KeyError) as e:
        st.error(f"Some details are missing or invalid: {e}")
        return
    pdf_path = str(Path(tempfile.gettempdir()) / "nelamitra_packet.pdf")
    out = run_case(case, pdf_path, filed_on=dt.date.today())
    res = out.result
    if res.status == "OK":
        st.success("Legal heirs found · ವಾರಸುದಾರರು")
        st.dataframe([{"Heir": h.name + (" (minor)" if h.minor else ""), "Relation": h.relation,
                       "Share": f"{h.share.numerator}/{h.share.denominator}", "Basis": h.basis}
                      for h in res.heirs])
        with st.expander("How this was worked out"):
            for s in res.steps:
                st.write("• " + s)
        if st.button("Explain in Kannada (AI, optional)"):
            try:
                st.write(llm.explain_in_kannada(res))
            except Exception as e:  # noqa: BLE001
                st.info(f"Kannada explanation unavailable ({e}); the table above is the result.")
    else:
        st.error("Please get legal help before filing · ಕಾನೂನು ಸಹಾಯ ಪಡೆಯಿರಿ")
        for r in res.referrals:
            st.write("• " + r)
    for w in res.warnings:
        st.warning(w)
    missing = [d.name for d in out.checklist if not d.have]
    if missing:
        st.markdown("**Missing documents:** " + "; ".join(missing))
    for f in out.findings:
        if f.level not in ("ok", "match"):
            st.warning(f"{f.kind}: {f.detail}")
    if out.tracker:
        st.caption(f"SIMULATION — if filed today, the 15-day notice ends {out.tracker.notice_ends}.")
    st.download_button("Download case packet (PDF)", Path(pdf_path).read_bytes(),
                       file_name="nelamitra_packet.pdf", mime="application/pdf")
    st.caption(res.rules_version)


with tab_result:
    if st.button("Prepare my case · ಪ್ರಕರಣ ಸಿದ್ಧಪಡಿಸಿ", type="primary"):
        show_result(build_case_dict())

with tab_operator:
    st.subheader("Operator mode")
    st.write("Load a saved case file (JSON) — for complex families or batch work at a service centre.")
    jf = st.file_uploader("Case JSON", type=["json"], key="opjson")
    if jf is not None and st.button("Run saved case"):
        show_result(json.loads(jf.getvalue().decode("utf-8")))
    st.download_button("Save the case you entered (JSON)", json.dumps(build_case_dict(), indent=2,
                                                                       ensure_ascii=False),
                       file_name="nelamitra_case.json", mime="application/json")
