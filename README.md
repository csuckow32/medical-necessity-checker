# Medical Necessity Checker — Educational Demo

This educational demo is a practice tool for
reviewing made-up provider notes. It checks a few labeled fields against two
fictional examples: HBOT and DEXA. The examples use real code labels for
learning, but the checklists are not real coverage policies.

> **Important:** This is an educational prototype, not a CMS product or a Medicare coverage determination. No policy is an authoritative LCD/NCD. Do not use it to make billing, coverage, clinical, or payment decisions. Use made-up data only; do not submit real patient information.

## Project scope

The project is intended as a limited classroom demonstration, not a finished
healthcare product. Its main features are:

- Check a made-up note using one of two practice checklists.
- Confirm the diagnosis found in the note and review the checklist results.
- Add practice visits to an audit, view the results, and make an improvement plan.
- Print a report or save and restore practice work in a file.

The app uses fixed rules and only recognizes certain labeled fields. It does not
understand every note, connect to patient records, or verify coverage, signatures,
or billing. There is no login or database, and saved files are not encrypted.
It uses Python with FastAPI for the server and HTML, CSS, and JavaScript for the
pages. Keeping the examples and rules limited makes the demo easier to test
and explain.

## Installation and local deployment

Requires Python 3.10 or newer and a modern browser. Open PowerShell in the project
folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

These commands use the virtual environment directly; PowerShell activation is not
required. Open <http://127.0.0.1:8000/> for the app or
<http://127.0.0.1:8000/docs> for interactive API documentation. Press `Ctrl+C` in
the terminal to stop the server. This URL is local to your computer, not a public
deployment.

Run the tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## User guide

1. Open **Checker**. Choose **DEXA pass** or **HBOT Grade II** from **Choose a demo note**,
   or paste a made-up note. Then select **Find diagnosis & checklist**.
2. Compare the diagnosis shown with the practice note, select it, and choose
   **Confirm diagnosis & check note**. Read the result and the information found in
   the note. The examples and results are for teaching, not real coverage decisions.
3. To review several practice visits, enter a visit ID and date and choose
   **Add visit to audit**. Repeat for other notes. In **Audit Tool**, enter the
   reviewer and date range and select **Generate audit report**.
4. Open **Dashboard** to review results and **CAP** to plan follow-up tasks.
   To keep work for later, choose **Save work to a file** on CAP after generating an
   audit. To restore it, select that file, confirm replacement, and choose
   **Check and restore saved work**.
Work is held in the current browser tab. Save it before refreshing or closing the
tab. A report-only download cannot restore work; saved work files contain full
practice notes and are not encrypted. Never enter real patient information.

For the manual demonstration check, select `DEMO-001`, enter `DX-DEMO-01`, and
select all three checklist items.

### Page navigation

The portal has five focused URL views: Home (`/`), Checker (`/checker`), Audit Tool
(`/audit`), Dashboard (`/dashboard`), and CAP (`/cap`). Shared navigation highlights the active view; browser Back/Forward and
direct links work. FastAPI serves the shared application shell for each known URL.

This uses lightweight client-side routing, not separate full HTML reloads or a new
framework. Only the selected workflow is shown. Moving through in-app links preserves
the notes, encounter sample, and CAP in memory without local/session storage. Dashboard rates and CAP
summaries update when the current audit or plan changes.

Refreshing or opening a link in a new tab starts a fresh workspace; export a resumable
workspace from CAP before leaving. Import it on the CAP page to restore work. Print
controls remain scoped to the selected report or document.

## Technical documentation

The application uses FastAPI and Pydantic for its API and validation, with HTML,
CSS, and JavaScript for the browser interface. JSON files under `app/data/` hold
the fictional rules. The backend evaluates supported labeled note fields and
recalculates audit results using those rules. There is no
database, login, browser-storage persistence, or production hosting configuration.
Exported workspace files are separate, unencrypted files that contain full notes.

The frontend keeps the shared application shell in `app/static/index.html`,
the navy/blue theme in `app/static/css/style.css`, and scripts under
`app/static/js/` (`navigation.js`, `app.js`, `notes.js`, `audit.js`, and
`improvement.js`). FastAPI serves these assets from the same origin; fetch calls
do not hard-code a backend port.

### Presentation

See [the presentation demo script](DEMO-SCRIPT.md) for a repeatable walkthrough,
including separate practice pass/fail notes, the expected four-encounter 50%
audit, CAP planning, and save/restore limitations. It intentionally does not
claim real CMS validation, independent billing checks, or measured trends.

## API documentation

- `GET /health` or `GET /status` — process health check.
- `GET /rules` — supported practice rule summaries.
- `GET /rules/{cpt}` or `GET /lcd/{cpt}` — one practice rule and its checklist identifiers.
- `POST /check` — evaluate a made-up procedure, diagnosis, and list of documentation checklist identifiers.
- `POST /notes/analyze` — extract explicit diagnoses and evaluate a matching HBOT or DEXA teaching checklist. Send `note` and `procedure`; resend with `confirmed_diagnosis` after reviewing candidates. Confirmation is checked against the current note. Unsupported combinations return `REVIEW_REQUIRED`, not non-coverage.
- `GET /note-policies` — list validated HBOT/DEXA note policies, evidence operators, examples, and limitations. This is separate from the legacy fictional-code `/rules` and `/check` manual demo.
- `POST /audits/report` — re-evaluate confirmed source-note encounters and calculate a stateless audit report. Accepts auditor, period start/end, and 1–100 unique encounters with ID, service date, note, procedure, and confirmed diagnosis. Scores cannot be supplied by the client.
- `POST /workspace/validate` — validate a versioned resumable workspace, including source notes, audit metadata, and CAP actions. Re-evaluates diagnosis confirmations; accepts no imported scores.

Example request:

```json
{
  "cpt": "DEMO-001",
  "icd10": "DX-DEMO-01",
  "documentation": ["DEMO-INDICATION", "DEMO-PLAN", "DEMO-SUPERVISION"]
}
```

The API deliberately does not interpret unknown diagnoses as non-covered. An unsupported procedure or diagnosis returns `REVIEW_REQUIRED`; only an explicit practice non-covered entry returns `FAIL`. A checked documentation item is a user attestation and does not verify the contents or adequacy of source records.

The form and API only accept fictional demonstration data. Do not enter real patient information or use the results for billing, coverage, clinical, or payment decisions.

## Troubleshooting and known limitations

- **PowerShell says running scripts is disabled:** use the direct
  `.\.venv\Scripts\python.exe` commands above instead of activating the environment.
- **`fastapi` is not recognized or a package is missing:** install the requirements
  with the virtual environment's Python and start the app with its `python.exe -m
  uvicorn` command shown above.
- **The page does not load:** make sure the server is still running and check the
  address printed in the terminal. If port 8000 is in use, run
  `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001` and
  open <http://127.0.0.1:8001/>.
- **A note needs review or a diagnosis is missing:** the checker only recognizes
  supported, explicitly labeled fields. Check the note format and selected procedure,
  then find and confirm the diagnosis again. Unknown cases are not coverage denials.
- **Work disappeared after a refresh:** browser-tab work is not automatically
  saved. Only a previously exported workspace can be restored.
- **A saved file will not import:** choose a workspace file, not a report-only JSON
  file, confirm replacement, and check the displayed validation message. The app
  rejects invalid files without replacing current work.

This is an educational prototype. The project repository is
<https://github.com/csuckow32/medical-necessity-checker>. No public deployment or
support contact is specified. For a classroom issue, share the error and steps to
reproduce it with the project maintainer; do not include patient data.

## Signed-note HBOT demonstration

1. Open the form and choose **HBOT Grade II** from the demo dropdown, or paste a fictional note.
2. Select **Find diagnosis & checklist**. The preview is `REVIEW_REQUIRED` until a diagnosis is confirmed.
3. Review the extracted diagnosis and its evidence, select it, and choose **Confirm diagnosis & check note**.
4. Inspect each criterion and its quoted evidence. The Grade II example returns a teaching `FAIL`. For a teaching `PASS`, change the grade to III, HBOT plan and supervision to `Documented`, session details to `ATA 2.0; duration 90 minutes`, weekly wound reassessment to `Documented`, and billing review to `Verified`.
5. Print the report. Notes are sent to the server for checking. The application does not
   save notes or diagnoses on the server or in browser storage.

The checker supports a limited set of clearly labeled, one-line fields:

```text
CPT: 99183
Diagnosis: E11.621 - Type 2 diabetes mellitus with foot ulcer
Wagner Classification: Grade III
Standard wound therapy: Failed
HBOT treatment plan: Documented
Physician supervision: Documented
Session details: ATA 2.0; duration 90 minutes
Weekly wound reassessment: Documented
Billing review: Verified
Electronically signed by: Dr. Example, DPM
```

Diagnosis codes are extracted only from `Diagnosis:` / `Diagnoses:` lines, not inferred from symptoms or incidental mentions elsewhere. The exact name `Type 2 diabetes mellitus with foot ulcer` is also supported. Other explicit codes are displayed for review but have no matching teaching policy. Negated, historical, and speculative diagnosis lines are excluded conservatively. Wagner grades 0–5 or I–V are accepted in the grade field. The extractor does not interpret arbitrary clinical prose, establish a complete diagnosis code set, or validate real code assignments.

For the remaining labeled fields, supported affirmative values are `Failed` (standard wound therapy), `Documented`, `Planned`, or `Recommended` (HBOT plan), and `Documented` or `Confirmed` (supervision). Explicit negative values such as `Not recommended`, `Not documented`, and `Not applicable` are not treated as satisfied. Signature text must follow `Electronically signed by:` or `Signed by:`; it is not authenticated or verified as legally valid.

Missing, unrecognized, or conflicting evidence requires review. After diagnosis confirmation, an explicit unmet criterion produces `FAIL` even if other items need review; every criterion remains visible. Only all-met criteria produce `PASS`. Changing the note clears its prior analysis and requires a fresh diagnosis confirmation. A CPT field that conflicts with the selected procedure prevents policy matching.

The JSON teaching checklist is in `app/data/hbot_note_rule.json`. It deliberately simplifies the diabetic-wound HBOT scenario; it is **not** CMS NCD 20.29 or a real jurisdiction-specific LCD, does not implement all coverage conditions (including duration and full standard-care requirements), and must not be used to determine actual policy applicability. No real LCD or NCD is fetched. These requirements would need authoritative sources, effective dates, service dates, jurisdiction selection, and expert validation before a real-policy workflow could be considered.

## DEXA teaching example

In Checker, choose **DEXA pass** or **DEXA fail** from the demo dropdown, analyze,
then confirm M81.0.
The following explicit labeled example passes the **fictional** rubric:

```text
PRACTICE NOTE - NOT A REAL PATIENT
CPT: 77080
Diagnosis: M81.0 - Age-related osteoporosis without current pathological fracture
DEXA indication: Documented
Osteoporosis risk factors: Documented
Prior Testing: No DEXA in the past 2 years
Provider interpretation: Documented
Provider Signature: Dr. Example
```

Changing prior testing to `Repeat DEXA too soon` or `DEXA within the past 2 years`
produces a teaching FAIL. Missing or conflicting fields require review. Indication,
risk-factor, and interpretation narrative can be included in separate details
fields but is not automatically interpreted as sufficient evidence. The exact full
diagnosis name also matches without a code; "without current pathological fracture"
is part of the name, not a negated diagnosis. Surrounding phrases such as "No",
"Possible", or "History of" still prevent a positive match.

Only M81.0 is supported for this DEXA example; M85.80 and Z78.0 have **not** been
asserted covered. The two-year interval is a fictional classroom rule, not verified
CMS frequency guidance. Dates, exceptions, complete coding, actual imaging
interpretation, and authentic signatures are not validated.

## Note-based audit dashboard

After confirming a note analysis, enter a practice visit ID (letters, digits, hyphen, underscore) and visit date, then select **Add visit to audit**. Repeat for each visit. Duplicate IDs are rejected case-insensitively; remove an existing row before replacing it. Enter the reviewer and audit period in the Audit Tool, then select **Generate audit report**. All visit dates must be inside that inclusive period.

The backend re-analyzes every source note. The report includes an encounter matrix, category counts and rates, evidence-linked findings, corrective-action recommendations, and an executive summary. It does not invent findings or assume a sample of ten; every submitted encounter is counted. A ten-row sample with seven passes calculates to 70%; this is not preloaded or hard-coded.

The overall teaching compliance rate is `PASS encounters / all submitted encounters × 100`.
This includes unsupported/unmatched rows, which remain `REVIEW_REQUIRED`.
Category rates are policy-specific: `MET / encounters matched to that policy × 100`.
Thus a DEXA row is `N/A` for HBOT criteria rather than missing Wagner documentation.
Unmatched rows display `UNMATCHED`, are reported separately, and are not assigned an
arbitrary category denominator. Missing evidence in a matched policy remains in
that policy's denominator. Reports namespace category IDs by policy ID, so shared
IDs such as `signature` are not combined across policies. A row with any explicit
unmet criterion fails; otherwise unresolved criteria require review. Rates round
to two decimal places. Risk is not assessed; no improvement forecast is generated.

This policy-scoped denominator intentionally replaces the old single-policy
full-sample category denominator. Unmatched-only audits have no category rates,
not invented zero-denominator percentages. Report JSON includes `rubrics` and
`unmatched_count`; the compatibility `rubric` field is populated only for a
single matched policy and is null for mixed/unmatched-only samples.

Rubric v2.0.0 adds three criteria to note evaluation, so previously complete v1 notes need these fields for a pass:

- `Session details: ATA 2.0; duration 90 minutes` — recognizes positive numeric ATA and whole-minute duration, **not** therapeutic appropriateness or authoritative ranges.
- `Weekly wound reassessment: Documented` — a **classroom rubric** requirement, not an assertion about NCD 20.29; `Not documented`, `Not performed`, and `Not applicable` are unmet.
- `Billing review: Verified` — a note-level attestation only; `Incorrect`, `Not supported`, and `Not verified` are unmet. This does not inspect a claim or independently validate CPT/diagnosis billing.

Missing, contradictory, or unrecognized values require review. The existing six criteria remain required. Qualifying diagnosis is the supported indication for this fictional rubric; there is no separate assertion that a real LCD/NCD lists it as covered.

Use **Print audit report** or **Download report JSON** to retain findings. Printing isolates the audit and includes encounter evidence. Downloaded report JSON includes the rubric version, metadata, category counts, findings, and quoted evidence, but not full source notes. Use the separate **Save work to a file** feature described below to resume work. There is no database or browser-storage persistence: the sample and source notes live only in this tab's memory, and are sent to the server when generating a report. Refresh/close loses unsaved work; the browser is asked to warn before leaving. Changing metadata or sample rows invalidates the prior report. Use made-up notes only.

## Improvement planning

- **CAP dashboard:** generate an audit to show the current calculated baseline and up to three categories with the most unmet/unresolved rows. Set a start date and target (default 95%). The goal date is exactly start +90 calendar days, not an approximate week/month. No trend or risk level is fabricated. Each action has an editable owner, deadline, and status; every initial status is **Not started**. Changing the start date does not change action deadlines. Task completion is user-reported, not a measured compliance outcome.
- **Resumable workspace:** after generating a current audit and completing the CAP fields, select **Save work to a file**. The versioned JSON contains full practice notes, encounter IDs/dates, auditor/period, and CAP target/actions/statuses. It is not encrypted. Unlike report-only JSON, this file can restore work. Select it, confirm replacement, and choose **Check and restore saved work**. The backend validates the format, bounds, unique encounters, dates, status values, and current source-note confirmations, then recalculates the audit. The browser replaces existing work only after validation and re-analysis succeed. Invalid imports leave existing work intact. Files are limited to 10 MB in the UI. A report-only export is not a workspace and is rejected.

No imported percentage is trusted. Restored results use the currently installed rubric, so they may differ after a rule update; exports are not a historical policy-version replay. CAP goals and deadlines are planning choices, not promises or real pre-billing enforcement. There is no automatic EMR integration, claims hold, task notification, provider authentication, or scheduled re-audit execution.

Mixed HBOT/DEXA encounters export and restore through the existing
`synthetic-hbot-workspace-v1` format. Its historical name is retained for compatibility;
no policy-specific scores are stored in it.

## Scalability & future work

Note policies are JSON data in `app/data/*_note_rule.json`, validated with Pydantic at
startup. The shared engine in `app/notes.py` selects a unique procedure/explicit
diagnosis pair, requires confirmation, and evaluates the configured criterion list.
The available operators are diagnosis confirmation, full-field affirmative/negative
pattern matching, and a numeric/Roman grade threshold. Policy identity, provenance,
diagnosis labels, labeled fields, patterns, thresholds, limitations, and sample notes
are data rather than procedure-specific branches in the evaluator.

To add a policy using these operators:

1. Add a `*_note_rule.json` file following an existing example, with a unique policy
   ID and unambiguous procedure/diagnosis mapping. Never label fictional rules as CMS.
2. Configure exactly one diagnosis-confirmation criterion and the applicable evidence
   criteria. Criterion IDs must be unique within the policy. Invalid regexes,
   missing operator settings, duplicate IDs/mappings, and unknown operators fail
   startup explicitly rather than silently producing a default result.
3. Add pass, fail, missing/conflicting evidence, diagnosis-extraction, and mixed-audit
   tests. Confirm the exact denominator and evidence shape.
4. The catalog, checker, audit, dashboard, and restore pipeline use the policy data.
   A dedicated example button still needs a frontend addition.

This demonstrates extensibility for supported rule shapes, **not** the ability to
handle all LCDs/NCDs unchanged. New timing/exception logic, multiple applicable
policies, jurisdiction, service-date/version selection, combinations of conditions,
authoritative code lists, and real clinical NLP require additional design, logic,
expert validation, and tests. Production work also requires secure persistence,
authentication, policy maintenance, and monitoring. A database would change how
rules are loaded, not make their coverage logic automatically correct.

## Updating demonstration rules

Edit `app/data/demo_rules.json`. Keep the policy label and provenance clear. For any future CMS-backed project, rules must be derived from current authoritative material, preserve source/version/effective-date and jurisdiction information, and account for applicable NCDs, LCDs, and related Billing & Coding Articles. This demo does not implement those production requirements.
