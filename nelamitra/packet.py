"""Printable UTF-8 case summary. Contains user-entered data; built only in memory."""
from html import escape
import json

from .guidance import CONCERNS, evidence, next_question, source_notes


def packet(state):
    case = state["case"]
    rows = []
    for field, value in case.items():
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False, indent=2)
        rows.append(f"<tr><th scope='row'>{escape(field)}</th><td><pre>{escape(str(value))}</pre></td></tr>")
    phase = escape(state["phase"])
    receipt = escape(state["seen"].get("receipt", "—"))
    sources = "".join(f"<li>{escape(en)} / {escape(kn)} — {escape(value)}</li>"
                      for (en, kn), value in evidence(state))
    question = " / ".join(next_question(state))
    basis = "".join(f"<li>{escape(en)} / {escape(kn)}</li>" for en, kn in source_notes(case))
    note = escape(state.get("handoff", "—"))
    unassigned = "To be agreed with the family / ಕುಟುಂಬದೊಂದಿಗೆ ನಿರ್ಧರಿಸಬೇಕು"
    contact = escape(state.get("handoff_contact") or unassigned)
    action = escape(state.get("handoff_action") or unassigned)
    concerns = [CONCERNS[key] for key in state["seen"].get("intake", {}).get("concerns", []) if key in CONCERNS]
    findings = "".join(f"<li>{escape(en)} / {escape(kn)}</li>" for en, kn in concerns)
    review = f"<h2>For review / ಪರಿಶೀಲನೆಗೆ</h2><ul>{findings}</ul>" if findings else ""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport"
content="width=device-width, initial-scale=1"><title>Nelamitra case summary</title>
<style>body{{font:1rem/1.55 "Segoe UI","Nirmala UI",sans-serif;color:#0B1018;max-width:48rem;margin:auto;padding:clamp(1rem,4vw,3rem);overflow-wrap:anywhere}}
header{{border-top:3px solid #142B4A;border-bottom:1px solid #b8c8d9;padding:1rem 0;color:#315B8A}}
h1,h2{{color:#142B4A;line-height:1.35}}h1{{font-size:clamp(1.65rem,4vw,2.6rem)}}h2{{font-size:1.2rem;margin:1.6rem 0 .5rem}}
aside{{background:#DCE8F5;border-left:3px solid #2563EB;padding:.8rem 1rem}}aside h2{{margin:0}}ul{{padding-left:1.3rem}}li{{padding:.35rem 0}}
table{{border-collapse:collapse;width:100%}}th,td{{padding:.5rem;text-align:left;vertical-align:top;
border-bottom:1px solid #b8c8d9}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;margin:0}}
summary{{cursor:pointer;color:#315B8A;padding:.65rem 0}}@media print{{body{{padding:0}}aside,li,tr{{break-inside:avoid}}}}</style>
<header><b>Nelamitra</b> · <span lang="kn">ನೆಲಮಿತ್ರ</span></header>
<h1>Case preparation / <span lang="kn">ಪ್ರಕರಣದ ವಿವರ</span></h1><p>Private working copy. Local simulation.
Family details are self-reported. Legal review is pending. No government filing.
<span lang="kn">ಇದು ಖಾಸಗಿ ಕರಡು. ಸ್ಥಳೀಯ ಡೆಮೊ ಮಾತ್ರ. ಸರ್ಕಾರಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಿಲ್ಲ.</span></p>
<aside><h2>Next step / <span lang="kn">ಮುಂದಿನ ಹಂತ</span></h2><p>{escape(question)}</p></aside>
<p>Operator note / ನಿರ್ವಾಹಕರ ಟಿಪ್ಪಣಿ — {note}</p>
<p>Reviewer named by the family or operator / ಪರಿಶೀಲಿಸುವವರು — {contact}</p>
<p>Agreed next step or item to bring / ಮುಂದಿನ ಹಂತ ಅಥವಾ ತರಬೇಕಾದ ದಾಖಲೆ — {action}</p>
{review}<h2>Sources / <span lang="kn">ಮಾಹಿತಿಯ ಮೂಲಗಳು</span></h2><ul>{sources}</ul><ul>{basis}</ul>
<p>Simulation receipt / ಡೆಮೊ ಸ್ವೀಕೃತಿ — {receipt}</p>
<details><summary>Full intake / ಸಂಪೂರ್ಣ ವಿವರ</summary><p>Workflow: {phase}</p>
<table>{''.join(rows)}</table></details></html>"""
