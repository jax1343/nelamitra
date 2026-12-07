"""Printable UTF-8 case summary. Contains user-entered data; built only in memory."""
from html import escape
import json

from .guidance import CONCERNS, evidence, next_question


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
    note = escape(state.get("handoff", "—"))
    concerns = [CONCERNS[key] for key in state["seen"].get("intake", {}).get("concerns", []) if key in CONCERNS]
    findings = "".join(f"<li>{escape(en)} / {escape(kn)}</li>" for en, kn in concerns)
    review = f"<h2>For review / ಪರಿಶೀಲನೆಗೆ</h2><ul>{findings}</ul>" if findings else ""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport"
content="width=device-width, initial-scale=1"><title>Nelamitra case summary</title>
<style>body{{font:1rem/1.5 system-ui;max-width:55rem;margin:auto;padding:1rem}}
table{{border-collapse:collapse;width:100%}}th,td{{padding:.5rem;text-align:left;vertical-align:top;
border-bottom:1px solid #999}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;margin:0}}</style>
<h1>Nelamitra · Case preparation / ಪ್ರಕರಣದ ವಿವರ</h1><p>Private working copy. Local simulation.
Family details are self-reported. Legal review is pending. No government filing.</p>
<p>Workflow: {phase} · Simulation receipt: {receipt}</p><ul>{sources}</ul>
{review}<h2>Next step / ಮುಂದಿನ ಹಂತ</h2><p>{escape(question)}</p>
<p>Operator note / ನಿರ್ವಾಹಕರ ಟಿಪ್ಪಣಿ — {note}</p><details><summary>Full intake / ಸಂಪೂರ್ಣ ವಿವರ</summary>
<table>{''.join(rows)}</table></details></html>"""
