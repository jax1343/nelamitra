"""Presentation for the bilingual case desk. Only escaped text enters case markup."""
from html import escape
from pathlib import Path

import streamlit as st

from .cases import parse_file
from .guidance import LABEL, evidence


def masthead():
    st.html(Path(__file__).with_name("desk.css"))
    if "return_language" in st.session_state:
        st.session_state.language = st.session_state.pop("return_language")
    with st.container(key="mast"):
        brand, language = st.columns([3, 1], vertical_alignment="center")
        with language:
            selected = st.selectbox("ಭಾಷೆ / Language", ["ಕನ್ನಡ", "English"], key="language")
        with brand:
            locale = "kn" if selected == "ಕನ್ನಡ" else "en"
            # The native widgets inherit the page language used by screen readers.
            # Both script literals are fixed here; no case data enters this markup.
            st.html(f'<div class="brand" lang="{locale}"><i aria-hidden="true"></i>Nelamitra <small lang="kn">ನೆಲಮಿತ್ರ</small></div>'
                    f'<script>document.documentElement.lang="{locale}";</script>', unsafe_allow_javascript=True)
    return selected


def sample_case(scenario, t):
    filename = t("case_male_clean.json", "case_kannada.json")
    case = parse_file((Path(__file__).resolve().parents[1] / "samples" / filename).read_bytes())
    if scenario == "spoken":
        case["deceased_name"] = t("Ravi", "ರವಿ")
    elif scenario == "documents":
        case["names_on_documents"]["death_certificate"] = t("Demo R.", "ಡೆಮೊ ಆರ್.")
    return case


def home_header(t):
    st.html(f"""
    <section class="desk-hero" lang="{t('en','kn')}">
      <p class="scope">{t('Karnataka / Land records', 'ಕರ್ನಾಟಕ / ಭೂ ದಾಖಲೆಗಳು')}</p>
      <h1>{t('Prepare your land inheritance case', 'ಜಮೀನಿನ ವಾರಸತ್ವ ಪ್ರಕರಣ ಸಿದ್ಧಪಡಿಸಿ')}</h1>
      <p class="intro">{t('Speak or type your family’s account. Compare it with the names on your documents, then decide what to do next.',
                          'ನಿಮ್ಮ ಕುಟುಂಬದ ವಿವರ ಹೇಳಿ ಅಥವಾ ಟೈಪ್ ಮಾಡಿ. ದಾಖಲೆಗಳಲ್ಲಿರುವ ಹೆಸರುಗಳನ್ನು ಹೋಲಿಸಿ ಮುಂದಿನ ಹಂತವನ್ನು ನಿರ್ಧರಿಸಿ.')}</p>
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
    else:
        st.info(t("No source names or land details have been entered yet.", "ಹೆಸರು ಅಥವಾ ಜಮೀನಿನ ವಿವರ ಇನ್ನೂ ನಮೂದಿಸಿಲ್ಲ."))
