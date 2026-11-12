"""Offline demo / backup demo: run a sample case and write the packet PDF.

Usage:  python demo_cli.py samples/case_male_clean.json
"""
import datetime as dt
import json
import sys
from pathlib import Path

from nelamitra.models import Case
from nelamitra.orchestrator import run_case


def main(path: str) -> int:
    case = Case.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
    out_pdf = Path("out") / (Path(path).stem + "_packet.pdf")
    out_pdf.parent.mkdir(exist_ok=True)
    out = run_case(case, str(out_pdf), filed_on=dt.date.today() - dt.timedelta(days=5))
    r = out.result
    print(f"Case: {case.deceased_name}  ->  {r.status}")
    if r.status == "OK":
        for h in r.heirs:
            print(f"  {h.name:<16} {h.share.numerator}/{h.share.denominator:<4} {h.relation}")
        print(f"  shares add up to: {r.share_total()}")
    for ref in r.referrals:
        print("  REFER:", ref)
    print("Missing documents:", [d.key for d in out.checklist if not d.have])
    print("Checks:", [(f.kind, f.level) for f in out.findings])
    print("Citations verified:", sum(c.verified for c in out.citations), "/", len(out.citations))
    print("Tracker (SIMULATION):", out.tracker.status if out.tracker else "not shown for referred cases")
    print("Packet:", out.packet_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "samples/case_male_clean.json"))
