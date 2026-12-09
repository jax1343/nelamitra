"""Run a synthetic rehearsal. Approval is an explicit CLI option."""
import argparse
import os
import secrets
from pathlib import Path

from nelamitra.cases import parse_file
from nelamitra.packet import packet
from nelamitra.sandbox import Sandbox
from nelamitra.store import Store
from nelamitra.workflow import advance, approve, new_state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default="samples/case_male_clean.json")
    parser.add_argument("--approve-simulation", action="store_true", help="Approve this local demo submission")
    parser.add_argument("--data-dir", default=os.getenv("NELAMITRA_DATA_DIR", "data"))
    parser.add_argument("--output", type=Path, help="Opt in to writing a private printable HTML copy")
    args = parser.parse_args()
    case = parse_file(Path(args.path).read_bytes())
    store = Store(args.data_dir)
    sandbox = Sandbox(args.data_dir)
    try:
        phrase = secrets.token_urlsafe(18)
        code = store.create(new_state(case, phrase))
        state = advance(store, code, sandbox)
        if args.approve_simulation and state["phase"] == "awaiting_approval":
            version, reviewed = store.read(code)
            print("Local rehearsal payload:", reviewed["seen"]["packet"]["simulation_payload"], flush=True)
            approve(store, code, version, phrase)
            state = advance(store, code, sandbox)
        print("SIMULATION:", state["phase"])
        print("Steps:", ", ".join(state["history"]))
        if state["seen"].get("receipt"):
            print("Local receipt:", state["seen"]["receipt"])
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as output:
                output.write(packet(state))
        print("Private resume code:", code)
        if not state["approved"]:
            print("Private citizen approval phrase:", phrase)
    finally:
        sandbox.close()


if __name__ == "__main__":
    main()
