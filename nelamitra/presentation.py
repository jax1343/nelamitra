"""Presentation for the bilingual case desk. Only escaped text enters case markup."""
from html import escape
from pathlib import Path

import streamlit as st

from .cases import parse_file
from .guidance import LABEL, evidence


def masthead():
    st.html(Path(__file__).with_name("desk.css"))
    brand, language = st.columns([3, 1], vertical_alignment="center")
    with brand:
        st.html('<div class="wordmark"><i aria-hidden="true"></i>Nelamitra <span lang="kn">ನೆಲಮಿತ್ರ</span></div>')
    with language:
        return st.selectbox("ಭಾಷೆ / Language", ["ಕನ್ನಡ", "English"], key="language")


def sample_case(scenario, t):
    filename = t("case_male_clean.json", "case_kannada.json")
    case = parse_file((Path(__file__).resolve().parents[1] / "samples" / filename).read_bytes())
    if scenario == "spoken":
        case["deceased_name"] = t("Ravi", "ರವಿ")
    elif scenario == "documents":
        case["names_on_documents"]["death_certificate"] = t("Demo R.", "ಡೆಮೊ ಆರ್.")
    return case


def home_header(t):
    case = sample_case("matching", t)
    survey = escape(case["land"]["survey_number"])
    st.html(f"""
    <section class="desk-hero" lang="{t('en','kn')}">
      <div class="desk-intro">
        <p class="scope">{t('Karnataka · Inheritance','ಕರ್ನಾಟಕ · ವಾರಸತ್ವ')}</p>
        <h1>{t('Prepare your land inheritance case','ಜಮೀನಿನ ವಾರಸತ್ವ ಪ್ರಕರಣ ಸಿದ್ಧಪಡಿಸಿ')}</h1>
        <p>{t('Tell your story, compare the names in your records and see what to do next.',
              'ನಿಮ್ಮ ವಿವರ ತಿಳಿಸಿ, ದಾಖಲೆಗಳಲ್ಲಿನ ಹೆಸರುಗಳನ್ನು ಹೋಲಿಸಿ ಮತ್ತು ಮುಂದಿನ ಹಂತವನ್ನು ತಿಳಿಯಿರಿ.')}</p>
      </div>
      <aside class="sample-folio">
        <div class="paper-title">{t('Fictional land record','ಕಾಲ್ಪನಿಕ ಭೂ ದಾಖಲೆ')}</div>
        <div class="parcel">{survey}</div>
        <dl><dt>{t('Village','ಗ್ರಾಮ')}</dt><dd>{escape(case['land']['village'])}</dd>
        <dt>{t('Name on RTC','ಪಹಣಿಯಲ್ಲಿರುವ ಹೆಸರು')}</dt><dd>{escape(case['names_on_documents']['rtc'])}</dd></dl>
      </aside>
    </section>""")


def case_sources(state, t):
    values = dict(evidence(state))
    order = ("owner", "rtc", "death_certificate", "survey", "village", "register", "register_village")
    concerns = state["seen"].get("intake", {}).get("concerns", [])
    marked = {LABEL["rtc"], LABEL["death_certificate"]} if "document_names" in concerns else set()
    if "reported_owner_name" in concerns:
        marked.add(LABEL["owner"])
    source_list([(LABEL[key], values[LABEL[key]]) for key in order if LABEL[key] in values], t, marked)


def source_list(items, t, marked=()):
    rows = "".join(f'<div class="{"check-source" if label in marked else ""}">'
                   f'<dt>{escape(t(*label))}</dt><dd>{escape(value)}</dd></div>' for label, value in items)
    if rows:
        st.html(f'<dl class="sources" lang="{t("en","kn")}">{rows}</dl>')
