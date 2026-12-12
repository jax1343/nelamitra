# Development status · 12 December 2026

The organizer's November 27 shortlist email gives **13 December 2026** as the prototype-development deadline. The email gives no cutoff time. The December 7 assignment email requests mentor approval before submission. The team leader finalizes the entry in the HackCulture event dashboard.

## December 12 submission review

The tested prototype is [release 2e796dd](https://github.com/jax1343/nelamitra/tree/2e796dd7d634ea898ab8405dc417d435d0a3f8f6). All 23 automated tests and all four browser journeys passed again, including recovery of the same receipt after server replacement and browser reconnection. The source, ZIP and 56-second demo downloaded without signing in. The local Kannada home screen opened in Edge.

The working app runs locally. A public interactive deployment, physical Android voice test, independent operator trial and Karnataka guidance review remain unverified. The team has a saved prototype entry. Mentor approval and final submission still need confirmation.

## December 9 release rehearsal

- Cloned the release from GitHub and installed its pinned requirements in a new Python 3.11 environment. The dependency check and all 23 automated tests passed.
- Rehearsed all four synthetic browser journeys in Edge and captured 14 states at three viewport widths. After replacing the local server process, the browser encountered a simulated network interruption, reconnected, and the citizen reopened the same receipt using a private resume code. Unsaved edits on disconnect remain a known limitation.
- Built the Docker image on GitHub's Linux runner. The first health probe received a reset during startup. After fixing the probe, the Linux rehearsal created an approved fictional Kannada case, replaced the container, reopened its encrypted case on the same volume, and found exactly one matching receipt. [Passing container rehearsal](https://github.com/jax1343/nelamitra/actions/runs/48309916790)
- Produced a captioned 56-second offline MP4 from the browser rehearsal and verified full decoding and playback in Edge. The walkthrough also includes a field trial sheet. [Backup demo](docs/nelamitra-judging-demo.mp4)
- Prepared the Render configuration for a single Docker service with durable SQLite storage. An account-authorized deployment, a public HTTPS check from a separate phone, and a restart on that host are pending. No hosting charges were initiated in the rehearsal.
- Pending human evidence: Kannada dictation on Android, an unaided café operator handoff and research-team sign-off on the specific Karnataka scenario. Optional Lyzr and Sarvam live accuracy, latency and costs are unmeasured. No physical device appeared in the Android device list on this laptop.

## Civic interface redesign

### Judge review fixes, December 8

- The interview asks how each document spelling was obtained and whether the family holds the document. A family can save and hand off recalled names. Rehearsal pauses until both spellings have a reported documentary source and both documents are marked as held. This threshold applies to the local demo. It does not establish a Karnataka legal requirement.
- Older unfinished cases have their evidence checked again. For an older approved request with a lost reply and incomplete evidence, the simulator looks up the operation first. An existing receipt is recovered. If no receipt exists, the case returns to intake. A café handoff can now retain an agreed reviewer and next step in the printable summary.
- Local extraction recognises more English, Kannada and mixed accounts. A will or dispute mention is quoted back to the citizen, who chooses the answer. On 12 synthetic development stories, correct suggestions increased from 5 to 17 of 17 expected fields. On 10 further synthetic stories written after the parser changes, the result was 9 correct, 4 missed and 0 incorrect suggestions. All four expected review topics were detected. The missed facts were two owner names and two unlabelled document spellings. Reproduce with `python tools/evaluate_stories.py`.
- Verification on Windows with Python 3.11 and Edge passed 23 automated tests and four browser journeys. The browser opened the saved handoff and exercised matching, misheard, conflicting and memory-only cases. The layout run captured 14 states each at 390, 820 and 1280 pixels wide.
- Pending before public judging: a real Kannada Android dictation session, an unaided café operator trial, measurements of time and provider costs, and verification of a public HTTPS deployment. The [walkthrough](docs/WALKTHROUGH.md) supplies the two field exercises. Research team: which official sources apply to the specific Karnataka inheritance scenario, and who can review the Kannada terms and referral advice?

The original landing screen repeated the start action in two equally weighted panels. The review screen mixed corrections, consent, receipts and file administration in one column. The revised home prioritises citizen intake and resume, with separate fictional examples and operator assistance. An original, locally bundled land-survey illustration is labelled fictional. The screen uses navy headings, blue controls, white reading surfaces and source-by-source comparisons with text explanations. The interview groups the family answer and original document entries before the parcel details.

Family-only spelling corrections can be saved inline without replacing document evidence. A confirmed conflict routes to the café handoff. The receipt appears before the source list. Lock clears the case and retains the selected interface language. The document language follows the Kannada/English switch. Motion is limited to control feedback and respects reduced-motion preferences.

QA uses Edge and synthetic records. Reproduce with `python -m unittest discover -s tests -v` and `python tools/browser_walkthrough.py --channel msedge --screenshots docs/screens --layouts out/layouts`. The browser checks keyboard entry, language switching, blank intake, missing evidence, family corrections, rejection of an invalid resume code, declining and approving a rehearsal, resuming the receipt in a fresh browser context and the operator export. Responsive checks also open the downloaded HTML itself. Windows socket-close diagnostics can occur when a disposable browser context closes.

**Judge’s critique.** The demo can show exactly which source disagreed and what the citizen approved. The interface does not yet have evidence from rural users or a physical Kannada dictation trial. Human translation review, screen-reader testing with users and live provider evaluation remain open. The diagram depicts fictional terrain, and every receipt comes from the local simulator.

Observed on December 8: all 17 unit and Streamlit screen tests passed. The browser run completed and produced 42 layout captures across 14 screens or states at three widths, including the downloaded handoff. A phone check initially measured overflow during component resizing. Embedded frames now respect the container width, and the check waits for resize processing before asserting the final dimensions.

## December 8 frontend and integration

The frontend uses the tested `bd6df9f` backend. Three selectable fictional samples work in Kannada and English. The dashboard uses the shared backend concern labels, groups each name with its source and highlights the entries needing attention. It keeps document confirmation unavailable for a family-only mismatch. Café handoff now acknowledges a saved note and downloads the corresponding packet without triggering a rerun. The family interview also allows an unspecified gender and no longer infers a spouse's gender.

On Windows with Python 3.11.9, `python -m unittest discover -s tests -v` passed 17 tests. The added screen regression exercises the Kannada misheard-name sample. `python tools/browser_walkthrough.py --channel msedge --screenshots docs/screens` launched the real app on loopback. It checked a matching case, a saved approval reopened in a new browser context, a corrected family answer at 390 × 844, and a confirmed document discrepancy with a downloaded HTML handoff. A previous run found that a handoff download could be cancelled during a rerun. The script now waits for the saved-note acknowledgement and verifies the actual downloaded file. See the [screenshots and demo script](docs/WALKTHROUGH.md).

The deliverable is a local simulation. HTTPS hosting, Docker execution, physical-device microphone accuracy, field trials and reviewed Karnataka legal guidance remain pending. Live Lyzr and Sarvam calls were outside these tests.

## December 7 backend verification

On Windows with Python 3.11.9 the original nine tests passed at `a4a9921`. After the source-comparison fix, all 14 tests passed with loopback HTTP available. Run `python -m unittest discover -s tests -v`. The approved CLI sample reached inspect, RTC lookup, packet preparation, approval, simulated submission and receipt confirmation. Reproduce with `python demo_cli.py samples/case_male_clean.json --approve-simulation` in a dedicated fictional-data directory (or set `--data-dir`).

The agent compares RTC and death-certificate entries separately from the family answer. Missing evidence, a possible transcription error, confirmed document differences, a reported will and a dispute have separate findings. A saved case with the old ambiguous finding is checked on read before an approval or handoff. Regression tests cover source values in the printable handoff, persistent human review after edits, and reopening an already receipted case. The existing lost-response test counts simulator receipts after restart.

At the December 7 backend checkpoint the dashboard lacked the new `reported_owner_name` label. The December 8 frontend integrates that finding.

### Final backend checks on December 7

In a new Python 3.11 virtual environment, `python -m pip install -r requirements.txt` succeeded and `python -m pip check` found no broken requirements. All **16 tests passed** with `python -m unittest discover -s tests -v`. Two regressions reproduced before their fixes:

- A lost response followed by removal of the parcel from the simulator register returned a rejection on retry despite an existing receipt. The simulator now checks its durable receipt first. After restart the case completed with exactly one receipt.
- A truncated WAV file could reach the transcription adapter. It now verifies available PCM data before transmission. Tests exercise consent, invalid audio, a mocked Kannada transcript and a timeout returning the typing fallback.

Both `python demo_cli.py samples/case_male_clean.json --approve-simulation` and `python demo_cli.py samples/case_kannada.json --approve-simulation` reached `complete` with a local receipt in separate temporary stores. Streamlit launched on loopback with `python -m streamlit run app.py --server.address=127.0.0.1 --server.headless=true`; the root page and `/_stcore/health` returned HTTP 200. The screen test drove the existing sample, lock, resume and approval path.

Docker was unavailable on this machine. No public staging target was supplied. No provider credentials were configured for live evaluation. Lyzr and Sarvam were exercised with mocks, and local story extraction ran offline. Android speech accuracy, café usability, evidence requirements for a specific Karnataka case and corresponding Kannada terminology still need field or research-team validation.

### Architecture research

Goal-directed questions are supported by [docassemble's interview documentation](https://docassemble.org/docs/interviews.html). The [University of Alberta Iron Tech winner](https://www.ualberta.ca/en/law/about/news/2021/4/iron-tech-win.html) gives a precedent for plain-language guided intake. The existing persisted workflow already selects questions from missing evidence and supports interruption, so we retained it.

[Landeed's Karnataka service](https://web.landeed.com/products/karnataka/inheritance-settled) describes a commercial offering. Its backend implementation was unavailable for comparison. The [official Bhoomi description](https://kalaburagi.nic.in/en/service/land-records/) describes mutation and status tracking. Our receipt is issued only by the local simulator. [Hackathon problem 1.2](https://thegavshackathon.com/docs/Tech4Bharat-2026-Problem-Statements.pdf#page=5) informs the case-preparation scope. Legal eligibility, inheritance shares and documentary sufficiency require independent review.

## December 3 baseline

## Working prototype

- A Kannada or English voice or typed account can suggest multiple fields. Local extraction recognises explicit labels and a small set of expressions. The optional Lyzr adapter accepts quoted evidence from one story and requires consent. Citizens can correct or ignore suggestions.
- The saved workflow chooses a next question, checks a synthetic RTC, pauses for a discrepancy or dispute, prepares a bilingual handoff, requests approval and confirms the local receipt. A confirmed document difference is retained as a distinct café review state.
- A private resume code opens one encrypted case. New submissions also require the citizen's separate approval phrase. Revisions invalidate earlier reviews. The citizen can decline and later request a new review.
- Simulator lookup, submission, rejection and status run over local HTTP with durable SQLite receipts. Lost replies can be retried without duplicate receipts. A rejected parcel can be revised.
- The CLI, Streamlit entry point, printable HTML and JSON export are runnable. A single-instance Docker deployment recipe is included.

## Verification

Python 3.11.9 on Windows. All **9 unittest cases passed** on December 3. Coverage includes clean intake, dispute, conflicting names and human handoff, lookup miss, incorrect/declined/stale approval, simulated rejection, restart after a dropped reply, exactly one persisted receipt, encrypted storage and deletion, bilingual story suggestions and mocked Lyzr output. A Streamlit screen test saves, locks, resumes and approves a case. The dependency check passed.

The approved CLI sample completed through status confirmation. The running web preview returned a healthy response. At a 390 × 844 Chrome viewport the Kannada sample opened, the voice control rendered, and the page fit without horizontal overflow. Physical-device microphone and transcription accuracy remain unmeasured.

## Open gaps and release dates

| By | Work and acceptance evidence |
| --- | --- |
| Dec 4–5 | Test the team's text-only Lyzr agent with synthetic Kannada and mixed-language accounts. Measure field accuracy, cost and latency. Test physical Android microphone permission, dictation correction and spoken prompts. |
| Dec 6–7 | Ask families and an operator to try the handoff. Compare assisted preparation time, corrections and ability to resume. Obtain reviewed legal guidance and Kannada copy. |
| Dec 8 | Verify container startup, persistent volume after replacement, HTTPS and weak-network behaviour on the selected staging host. Verify browser/provider data handling before using real records. |
| Dec 9 | Freeze features, run an independent checkout and three-case rehearsal, record measured outcomes and a backup demo. |
| Dec 10 | Ship the tested submission and verify all links from a separate device. |

Known limits: unsaved browser edits can be lost on disconnect. The resume code is a bearer secret and permits viewing, editing, export and deletion. Café assistance assumes the citizen sets and keeps their approval phrase privately. There is no staff identity system or account recovery. Cloud speech and Lyzr live calls have not been verified. No external hosting, government credentials or verified legal rules have been supplied.

## Baseline audit

Audited every tracked file on upstream main at 52440c9 (one commit, six files).

| File | Observation |
| --- | --- |
| app.py | Streamlit family interview and JSON export exist. Core, RTC extraction, speech and packet imports cannot resolve. Results disappear on rerun. Shared temporary PDF filename could cross case boundaries. Unvalidated imports and raw provider errors can reach users. |
| demo_cli.py | Imports the same missing core and defaults to a nonexistent fixture. |
| README.md | Describes 32 tests, a rules engine, knowledge base, citations, samples and packets absent from the Git tree. |
| RESEARCH.md | Contains conflicting notice periods, secondary sources and a stated lack of advocate review. Preserve as research history. |
| requirements.txt | Unbounded dependencies, no reproducible start or deployment configuration. |
| .env.example | Placeholder provider keys only. No working integrations in this revision. |

Baseline on Python 3.11.9: unittest discovery failed (missing tests directory). CLI failed importing nelamitra. Web launch initially failed (Streamlit absent). No prior passing test count can be verified.

## Priorities from the baseline audit

1. **P0** Restore runnable intake, CLI and persistent workflow. Gate sandbox writes on explicit approval. Block ambiguous inputs, survive outages and test restarts.
2. **P0** Provide a synthetic demonstration and deployment recipe with durable storage, isolated case access and no implicit external processing.
3. **P1** Pilot Kannada and English intake, confirm dictation before applying, test mobile layout and shared-device operator handoff.
4. **P1** Exercise an actual host and handset with synthetic records. Collect measured voice quality from native speakers.
5. **After verification** Integrate only approved legal rules and authorized government test endpoints. Re-test against versioned fixtures before release.

## Request for the research team

The Kalaburagi district administration lists RTC, mutation extract and status services. Its general service description is a starting point. Please identify the official inheritance-specific instructions for the demo district and date, what a reviewer should do when the two spellings differ, and how these steps should be explained in Kannada. [Government Bhoomi service description](https://kalaburagi.nic.in/en/service/land-records/)

Please supply jurisdiction and effective dates, primary source text and reviewer sign-off for supported inheritance scenarios, mandatory documents and exceptions, dispute/referral criteria, notice periods and escalation contacts. Please verify case consent, retention and operator access requirements. For each approved agency test API, provide owner authorization, contract, authentication method and synthetic test identifiers through the appropriate secure channel. Please review Kannada prompts with native speakers. These are open requests for the research handoff.
