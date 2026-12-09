# Nelamitra · ನೆಲಮಿತ್ರ

Kannada-first inheritance case preparation for the Tech4Bharat prototype. Use fictional data. The app compares family-reported details with an explicitly labelled local land-register simulation. It can prepare a café handoff or an approved rehearsal with a local receipt. Ownership, inheritance shares and government filing are outside the prototype.

## Run locally

Use Python 3.11. From the repository root on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m streamlit run app.py --server.address=127.0.0.1
```

On Linux or macOS, substitute `.venv/bin/python` for the Windows interpreter path. Open the localhost URL printed by Streamlit. The demo needs loopback TCP access and a writable data directory. Core case preparation works without API keys.

## Three-minute walkthrough

[Download the 56-second offline demo](docs/nelamitra-judging-demo.mp4). This captioned walkthrough uses screens from two fictional cases. It shows a citizen-approved rehearsal and a document discrepancy referred to the café.

The [judging walkthrough](docs/WALKTHROUGH.md) has desktop and mobile screenshots, a timed demo and browser verification instructions. The home screen offers matching names, a misheard family name or conflicting documents in either language.

1. Select Kannada or English and choose the sample family. Confirm the details and choose a private citizen approval phrase. Save the case and keep its resume code. The two secrets have different purposes.
2. For a difficult case, edit the fictional death-certificate entry in the draft. Compare it with the RTC entry. If the two originals differ, confirm that observation and download the bilingual café handoff. If both documents agree and only the family-reported name differs, check and correct the family answer in the draft. Any reported will or dispute still requires human review. Editing the draft leaves both official documents untouched.
3. With a matching case, inspect the simulated request. Decline it or enter the citizen phrase to approve. An approved request receives a simulation receipt and a status check. Lock the screen and reopen with the resume code to see the saved result.
4. For a new case, speak or type a fictional narrative. Try “My father Demo Ravi passed away. Village: Demo Village, survey number: DEMO-45.” Review the suggested facts before copying them into the interview. Leave unknown fields blank. The agent asks for missing comparison details. For a Kannada example use “ನನ್ನ ತಂದೆ ಡೆಮೊ ರವಿ ನಿಧನರಾದರು. ಗ್ರಾಮ: ಮಾದರಿ ಗ್ರಾಮ, ಸರ್ವೆ ಸಂಖ್ಯೆ: DEMO-46.” Use **Listen** for optional spoken prompts.

The register contains two fictional parcels, DEMO-45 and DEMO-46. An absent survey number produces a handoff. Sandbox submission carries an operation ID and synthetic parcel reference. The receipt is stable across retries, including a lost response. There is no live government connection.

For each document name, record whether the family has the document and how they obtained the spelling. A name recalled from memory can be saved and printed. Rehearsal requires the family to report holding each document and reading its name from a copy or original. This is a demo safeguard. The app cannot authenticate documents. A handoff can record who agreed to review the case and what the family will do next.

## Speech and optional Lyzr

The local interview can highlight the family's own words about a will or dispute. The citizen chooses the answer. To see where local extraction succeeds and misses details, run `python tools/evaluate_stories.py`. The two sets of fictional transcripts evaluate text extraction only.

Browser dictation and text-to-speech depend on browser, device, language and permission. Microphone access normally requires localhost or HTTPS. Browser dictation can send audio to the browser's speech service. Typing works throughout. When `SARVAM_API_KEY` is configured, a consent-gated 30-second recording can also be transcribed through Sarvam.

Local suggestions use a small set of English and Kannada expressions and field labels. For more varied free-form input, configure a text-only Lyzr Studio agent without external tools, and set `LYZR_API_KEY` and `LYZR_AGENT_ID` in the server environment. The app sends the fictional story only when the user selects the Lyzr option and requests suggestions. A fresh session is used for each call. Unknown fields and proposed values absent from the narrative are discarded. The user reviews all suggestions. Provider failure leaves manual intake available. Local tests exercise the adapter with mocked responses. Live inference and credit usage require verification with the team's account. [Lyzr chat endpoint](https://docs.lyzr.ai/agent-apis/agents/Chat)

## Storage, handoff and deployment

Case memory uses encrypted SQLite records keyed by a random private resume code. The separate citizen approval phrase is stored as a salted scrypt verifier. A holder of the resume code can view, edit, export or delete the case. A changed case needs fresh approval. A legacy draft without an approval phrase can be exported and imported as a new case. Exports contain private plaintext. The prototype has no account recovery. Local checkout paths under OneDrive can sync data; use a private, access-controlled `NELAMITRA_DATA_DIR` outside synced folders for a pilot. Public demonstrations should use synthetic cases only.

For a single-instance host with Docker:

```sh
docker build -t nelamitra .
docker run --rm -p 127.0.0.1:8501:8501 -v nelamitra-data:/data nelamitra
```

Use a persistent volume and an HTTPS reverse proxy for a hosted phone demo. The container runs as a non-root user. The HTTP simulator binds only to loopback. Docker execution and public hosting are pending host verification.

For a terminal rehearsal:

```sh
python demo_cli.py samples/case_male_clean.json --approve-simulation
```

Omit the approval flag to stop at review. The CLI prints private resume information for this synthetic case. Add `--output out/summary.html` for a printable copy. See [development status](DEVELOPMENT_STATUS.md) for measured results, pending work and questions for research.
