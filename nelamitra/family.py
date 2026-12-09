import streamlit as st

def person_form(prefix: str, label: str, allow_children: bool, t=lambda en, kn: en) -> dict:
    name = st.text_input(label + " · " + t("Name", "ಹೆಸರು"), key=prefix + "n", max_chars=180)
    choices = {None: t("Unspecified", "ತಿಳಿಸಿಲ್ಲ"), "M": t("Male", "ಪುರುಷ"), "F": t("Female", "ಮಹಿಳೆ")}
    gender = st.radio(t("Gender", "ಲಿಂಗ"), list(choices), horizontal=True, key=prefix + "g", format_func=choices.get)
    alive = st.checkbox(t("Alive when the owner died", "ಮಾಲೀಕರು ನಿಧನರಾದಾಗ ಜೀವಂತವಾಗಿದ್ದರು"), True, key=prefix + "a")
    d = {"name": name, "alive_at_death": alive,
         "minor": st.checkbox(t("Under 18", "18 ವರ್ಷಕ್ಕಿಂತ ಕಡಿಮೆ"), key=prefix + "m"),
         "died_after": st.checkbox(t("Has died since", "ನಂತರ ನಿಧನರಾಗಿದ್ದಾರೆ"), key=prefix + "d") if alive else False}
    if gender:
        d["gender"] = gender
    if not alive and allow_children:
        sp = st.text_input(t("Spouse's name, if alive when the owner died", "ಮಾಲೀಕರು ನಿಧನರಾದಾಗ ಜೀವಂತವಾಗಿದ್ದ ಸಂಗಾತಿಯ ಹೆಸರು"), key=prefix + "sp", max_chars=180)
        if sp:
            d["spouse"] = {"name": sp, "alive_at_death": True}
        n = st.number_input(t("How many children did they have?", "ಅವರಿಗೆ ಎಷ್ಟು ಮಕ್ಕಳಿದ್ದರು?"), 0, 15, 0, key=prefix + "k")
        d["children"] = []
        for j in range(int(n)):
            st.text(f"{name or label} · {t('Child', 'ಮಗು')} {j + 1}")
            d["children"].append(person_form(f"{prefix}c{j}_", t("Grandchild", "ಮೊಮ್ಮಗು"), False, t))
    return d
