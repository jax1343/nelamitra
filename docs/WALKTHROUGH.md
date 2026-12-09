# Three-minute judging walkthrough

Use a fictional case. The demo works with the local simulator and without provider keys. The family answer, both document entries and the demo register each have an identified source. The app does not establish legal ownership.

**Offline backup:** [Download the 56-second MP4](nelamitra-judging-demo.mp4). It uses captioned screens captured from the application and plays without audio. It shows intake, confirmation, a local receipt and a second family's café handoff.

| Time | On screen | What to show |
| --- | --- | --- |
| 0:00–0:25 | Kannada home | Switch to English if needed. Show the choice between speaking, typing or opening a fictional family. |
| 0:25–1:15 | Misheard family name | Choose this sample, open it, enter a fictional private approval phrase of at least ten characters and tick the save consent. Compare the three names. Correct the family’s answer in the inline field and select **Save corrected name**. The two document entries keep their original values. |
| 1:15–2:00 | Approval and resume | Privately retain the resume code. Review the displayed rehearsal payload and approve with the separate phrase. Show the local receipt, lock the screen and resume. The same receipt appears. Keep the resume code and approval phrase off recordings. |
| 2:00–3:00 | Conflicting documents | Lock and open this second sample. Save with a new fictional phrase. Compare the RTC and death-certificate entries and confirm the originals differ. Add a question in **JanAI Café handoff**, save it and download **Printable private summary**. The conflicting case stays open for review. |

For a shorter happy-path demo, **Matching names** goes directly to approval after intake. Use a keyboard when browser speech is unavailable. Spoken playback is optional.

To challenge the demo, open **Matching names**, leave the two names unchanged, mark their source as **Recalled by the family** and clear the two document checkboxes. Save the draft. The family can download a summary showing the source of each name. The agent pauses for evidence. In the café handoff, enter a reviewer and a specific next step agreed with the fictional family and check both in the download.

## Field check before judging

Ask a Kannada speaker to describe an invented family case in their own words on an Android phone. Let them use the microphone, review the text, correct a name, save the draft and explain the next step unaided. Record the phone/browser, elapsed time, corrections, and where they needed help. Repeat once with microphone permission denied. Count transcription errors separately from incorrect or missed suggestions.

Give only the exported fictional summary to a café operator. Ask which spellings came from a document, what remains unknown, who agreed to act, and whether anything was filed. Record their answers before explaining the intended workflow. Report observed times, costs and misunderstandings with the number of participants.

Record one row per completed exercise. Use participant roles and fictional facts only.

| Exercise | Device / language | Time | Corrections / help needed | Participant's own explanation of the next step |
| --- | --- | --- | --- | --- |
| Family, microphone allowed | | | | |
| Family, microphone denied | | | | |
| Operator, summary only | | | | |

## Public demo setup

The release includes a [Render Blueprint](../render.yaml) for a single Docker instance in Singapore with a 1 GB disk mounted at `/data`. Select branch `codex/demo-release` when importing the Blueprint. The dashboard shows the recurring charge before creation. The release runs with fictional data and without speech-provider keys. The assigned HTTPS address is available after deployment.

From another device on mobile data, open the assigned address, save a fictional case and privately retain its resume code and receipt. Redeploy the service, open a fresh browser session and verify the same receipt. Check that the family can still download its summary. Publish the judge link only after this check succeeds. [Render persistent disk guide](https://render.com/docs/disks)

## Browser evidence

These images come from the running Streamlit app. The desktop view is 1280 × 900. The simulated phone viewport is 390 × 844.

For the responsive audit, add `--layouts out/layouts` to the browser walkthrough command below. It captures the main journeys, negative cases and printable handoff at 390, 820 and 1280 pixels wide. It uses temporary synthetic cases.

![English home](screens/home-english.png)

![Kannada mobile home](screens/home-kannada-mobile.png)

![Confirmed document mismatch](screens/document-review.png)

From the project root, install Playwright in a test environment and run `python tools/browser_walkthrough.py --channel msedge` with Microsoft Edge installed. For bundled Chromium, run `python -m playwright install chromium` and omit the channel. The walkthrough creates a temporary database, opens isolated browser contexts and checks the downloaded HTML against the on-screen fictional case. Pass `--screenshots docs/screens` to refresh the examples.

## Design references

We reviewed the organizer's award records for ten related civic-technology projects. They are references for interaction design. Their awards span first prize, shared second place, design and other named awards.

| Organizer record | Projects and recognition |
| --- | --- |
| [Georgetown 2022 Invitational](https://www.law.georgetown.edu/tech-institute/programs-and-initiatives/georgetown-justice-lab/iron-tech-lawyer-invitational/) | Gladue Submissions Assistant (first), Denver Area Street Law Navigator and Afterlife (shared second). |
| [Georgetown 2020 Invitational](https://www.law.georgetown.edu/tech-institute/programs-and-initiatives/georgetown-justice-lab/iron-tech-lawyer-invitational/iron-tech-lawyer-invitational-2020/) | EC Casebank (first), Next Step Advisor (second), i-Claim (honorable mention). |
| [Georgetown 2020 competition](https://www.law.georgetown.edu/tech-institute/programs-and-initiatives/georgetown-justice-lab/iron-tech-lawyer-invitational/iron-tech-lawyers-competition-2020/) | Migrante Ayudar (winner). |
| [Georgetown 2018 competition](https://www.law.georgetown.edu/tech-institute/programs-and-initiatives/georgetown-justice-lab/iron-tech-lawyer-invitational/iron-tech-law-competition-2018/) | New Orleans Release Date Calculator (winner), STAN (excellence in design), Florida Interpersonal Violence Help App (social media award). |

Three public interfaces could be directly inspected. The [Gladue assistant](https://trulaw.neotalogic.com/a/gladuehelp) identifies who its draft is for and offers changes to prior answers. [Migrante Ayudar](https://georgetown.neotalogic.com/a/trlalive) opens with tasks a worker can recognize. [EC Casebank](https://cuthchow.github.io/ECCasebank/) identifies the source of comparison data. Nelamitra uses these patterns for the home choices, draft correction and source-labelled comparison. The remaining references are based on award records and descriptions. No competition shortlist, live government access or legal validation is implied.
