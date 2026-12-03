import streamlit as st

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
