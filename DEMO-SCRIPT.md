# Educational demo presentation script

## Preparation

Start the FastAPI application using the README instructions. Use the address printed
by the server; the current demonstration server may use port 8765 rather than 8000.
Open Home in one tab and use the in-app navigation. Do not refresh during the demo
unless you have exported a resumable workspace.

Use fictional notes only. This application implements a simplified teaching rubric,
not authoritative CMS coverage rules or independent billing verification.

## 1. Introduction - Home

"Hello, my name is Christina. This educational demo is a small practice tool for
checking made-up provider notes against
two example checklists. It does not make Medicare coverage or clinical decisions."

Show the five workflow links.

## 2. Problem and scope

"Documentation review involves checking notes against a set of requirements.
This project demonstrates that process with two made-up examples: HBOT for a
diabetic wound and DEXA for osteoporosis."

## 3. Architecture

"The app uses Python and FastAPI to check notes against fixed rules. The pages use
HTML, CSS, and JavaScript. Work stays in the current browser tab, and a file can
be saved to continue later. There is no database or login."

Optional: show the API documentation at `/docs` in a separate tab.

"Both examples use the same basic checker. The practice rules are stored in JSON
files. Supporting real policies would take more research, development, and expert
review and is outside this project."

## 4. Live checker - explicit failure

Open **Checker**, choose **HBOT Grade II** from the demo dropdown, then **Find diagnosis &
checklist**. Select the E11.621 candidate and choose **Confirm diagnosis &
check note**.

"The extractor found an explicit diagnosis in a labeled field; it did not infer
a new diagnosis from symptoms. I confirm the candidate against the source note.
The result is a teaching FAIL: Grade II and other explicit negative values do
not satisfy the fictional rubric. Every criterion shows its evidence. Signature
text is detected, but the signature is not authenticated."

Add this result as encounter `DEMO-FAIL`, service date `2026-08-01`.

## 5. Live checker - a complete practice example

For demonstration only, replace the note with this separate fictional case:

```text
PRACTICE NOTE - NOT A REAL PATIENT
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

Analyze, review the candidate, and confirm again. Add encounter `DEMO-PASS`,
service date `2026-08-02`.

"This separate made-up case satisfies all nine teaching fields and produces
PASS. A real record must never be changed or fabricated just to obtain a pass.
Missing or conflicting evidence instead requires review. Neither this result
nor a billing-review attestation proves actual coverage or billing accuracy."

## 6. Second policy - DEXA

Choose **DEXA pass** from the demo dropdown, analyze, select M81.0, and confirm.

"The same evaluator now selects a different policy: DEXA 77080 / M81.0.
Its checklist uses indication, risk factors, prior testing, interpretation, and
signature text instead of HBOT's wound-specific fields. The supplied explicit
attestations pass this teaching rubric. They do not prove real coverage, and the
two-year interval is a fictional rule."

Add encounter `DEXA-PASS` dated `2026-08-03`. Choose **DEXA fail** from the dropdown,
analyze and confirm to show an explicitly unmet interval. Add encounter
`DEXA-FAIL` dated `2026-08-04`.

## 7. Audit Tool

Open **Audit Tool**. Enter `Example reviewer`, start
`2026-07-01`, and end `2026-09-30`. Generate the report.

"The backend re-evaluates all four source notes. This demonstration has two passes
out of four encounters, so its teaching compliance rate is 50%, not a preloaded
70%. Category rates use only rows matched to that policy: a DEXA row is N/A for
Wagner grade, not a documentation failure. Unmatched encounters remain in the
overall denominator and are reported separately."

Show the matrix, criterion rates, evidence, and report print/download controls.

## 8. Dashboard

Open **Dashboard**.

"This page displays the current calculated baseline, category breakdown, and
documentation gaps. The target is a planning goal. The app does not invent a
trend, risk rating, or improvement forecast from a single audit."

## 9. Corrective Action Plan

Open **CAP**. Show the target, editable owners and deadlines, and action statuses.
Mark one action **In progress**.

"The plan starts with every task marked Not started. Status updates are entered
by the user; the application does not verify task completion or automatically
hold claims. The goal date is 90 calendar days after the selected start date.
Task completion does not itself establish improved compliance."

Return briefly to Dashboard to show the updated progress, then return to CAP.

## 10. Save and restore

Select **Save work to a file** and verify the file downloaded.

"A report-only download contains results and excerpts. A resumable workspace
also includes full practice notes and the CAP, and is not encrypted.
Import validates the inputs and recalculates results using the installed
rubric. Invalid files leave the existing workspace intact."

Optional: choose the exported file, confirm replacement, and import. Never
demonstrate this with real patient information.

## 11. Closing

"This project demonstrates structured evidence review, reproducible teaching
rules, calculated audit reporting, and corrective action planning. Future
real-world use would require authoritative policy sourcing and versioning,
jurisdiction and service-date handling, expert validation, secure data handling,
and appropriate authentication. Those are outside this prototype's scope."
