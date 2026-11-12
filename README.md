# NelaMitra · ನೆಲಮಿತ್ರ — prototype v0.1

Free, Kannada-first **pauti khata (land inheritance) case-readiness assistant** for Karnataka.
It prepares a complete, correct inheritance case before the family meets officials, lists every
legal heir (including daughters) using a deterministic rules engine, catches document mismatches,
and refers disputed or out-of-scope cases to legal aid. **It does not file, give legal advice or
decide disputes.**

Repository: https://github.com/jax1343/nelamitra  ·  Sources: see [RESEARCH.md](RESEARCH.md)

## Quick start (Windows/macOS/Linux, Python 3.10+)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v        # expect: Ran 32 tests ... OK
python demo_cli.py samples/case_male_clean.json # offline demo, writes out/*_packet.pdf
streamlit run app.py                            # web app at http://localhost:8501
```

Optional AI features need keys in your environment (see `.env.example`):
`ANTHROPIC_API_KEY` (RTC reading, Kannada explanation) and `SARVAM_API_KEY` (Kannada speech).
Everything else runs offline.

## Folder structure

```
nelamitra/
├── RESEARCH.md             All research sources and links
├── app.py                  Streamlit UI (family + operator modes)
├── demo_cli.py             Offline demo / backup demo
├── requirements.txt  .env.example  README.md
├── config/citations.yaml   Quotes allowed in packets (must verify against kb/)
├── kb/                     Knowledge base (team-written notes; add official texts)
├── samples/                3 sample cases (clean male owner, female owner, referral)
├── tests/                  32 unittest tests
├── out/                    Generated packets
└── nelamitra/
    ├── models.py           Case and Person data model
    ├── heir_engine.py      Deterministic heirs + stop-and-refer rules  <- legal core
    ├── checklist.py        Document checklist
    ├── mismatch.py         Name / survey number / extent / date checks
    ├── kb.py               Offline search + citation verifier
    ├── packet.py           Packet PDF (English; Kannada shown in the app)
    ├── tracker.py          SIMULATED 15-day notice timeline
    ├── orchestrator.py     Next-question logic + runs the tools in order
    ├── llm.py              Optional Claude calls (extraction, explanation)
    └── speech.py           Optional Sarvam speech-to-text
```

## Scope of v0.1 (be honest about this)

- Hindu Succession Act 1956 as amended 2005 (Hindu, Buddhist, Jain, Sikh); no will; no dispute.
- Male owner: self-acquired land only. Female owner: s.15(1)(a) heirs.
- Everything else -> REFER (legal aid / advocate). Rules are **not yet advocate-reviewed**.
- Tracker is a simulation. No live Bhoomi / Nadakacheri integration.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `ModuleNotFoundError: nelamitra` | Run commands from the project root folder |
| `streamlit: command not found` | Activate the venv, then `pip install streamlit` |
| "Automatic reading not available" | Set `ANTHROPIC_API_KEY`, or type the fields by hand |
| Kannada shows as boxes in the PDF | Expected: the packet is English; Kannada is in the app |
| A test fails after editing rules | Do not change expected values without an advocate's check |
