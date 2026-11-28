# ComplyLoop Audit Tool

## Capstone Project

The ComplyLoop Audit Tool is a capstone web app for practicing documentation
review with synthetic provider notes and sample checklists. Its audit findings
and corrective plans are simulations, not actual compliance or Medicare coverage
determinations.

- **Live demo:** [Open the application](https://medical-necessity-checker.onrender.com/)
- **GitHub repository:** [View the project](https://github.com/csuckow32/medical-necessity-checker)

## Project Scope

The application demonstrates documentation review and corrective planning with
illustrative criteria.

- **Included:** Finding supported diagnosis codes, checking selected labeled
  fields, summarizing simulated encounters, viewing pass rates, building a
  Corrective Action Plan (CAP), and exporting or restoring a session.
- **Not included:** Medicare coverage decisions, clinical diagnosis or care
  advice, actual billing review, real patient data, user accounts, or cloud
  database storage.

## What It Can Do

- Find supported diagnosis codes in a synthetic note.
- Check selected labeled fields against a sample checklist.
- Combine simulated encounters into an audit summary.
- Track simulated pass rates and items flagged for review.
- Build a Corrective Action Plan with editable tasks, owners, and due dates.
- Export the audit and plan to a local file and restore them later.
- Print or download audit summaries.

## Technology Stack

- **Backend:** Python, FastAPI, Pydantic
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** Pytest, HTTPX
- **Hosting:** Render
- **Code repository:** GitHub

## Installation

The live demo can be used in a browser without installation. To run a local
copy, install Python 3.10 or newer, open PowerShell in the project folder, and
run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Once the server starts, open <http://127.0.0.1:8000/> in your browser. Press
`Ctrl+C` in PowerShell to stop it.

## User Guide

1. Open **Chart Review** and select a sample note, or paste a ficticious note.
2. Review and confirm the diagnosis found in the note.
3. Check the results and add the encounter to the audit sample.
4. Open **Audit Findings** to generate and export a report. Use **Dashboard**
   to see results and **Corrective Plan** to set tasks and deadlines.
5. To restore your work later, select **Export audit & CAP file** on
   **Corrective Plan** before refreshing or closing the tab. Import that file
   to restore the audit and plan. An audit report contains excerpts and cannot
   restore a session.

Use synthetic information only; never enter real patient records, including
de-identified records. Exported session files contain full notes and plan
details without encryption or password protection. Store them securely.

## Technical Documentation

The browser sends notes and encounters to the FastAPI backend, which checks
selected text patterns against example criteria and returns simulated results.
Work remains in the browser tab and is not stored in a database.

| File or folder | What it does |
| --- | --- |
| `app/main.py` | Starts the FastAPI app and defines web and API routes. |
| `app/notes.py` | Finds supported diagnoses and checks labeled note fields. |
| `app/rules.py` | Loads and validates sample manual-checklist rules. |
| `app/audit.py` | Builds aggregate audit reports. |
| `app/workspace.py` | Validates saved session files. |
| `app/models.py` | Defines shared data structures. |
| `app/service.py` | Runs the manual checklist check. |
| `app/data/` | Stores sample JSON rules and note checklists. |
| `app/static/` | Contains the HTML, CSS, and browser scripts. |
| `tests/` | Contains the automated test suite. |

## API Documentation

- `GET /health` - Check whether the server is running.
- `GET /rules` and `GET /note-policies` - List sample checklists.
- `GET /rules/{procedure}` - Get a sample manual checklist for a procedure.
- `POST /check` - Evaluate manually selected checklist items.
- `POST /notes/analyze` - Find supported diagnoses and check labeled note fields.
- `POST /audits/report` - Generate an audit report from simulated encounters.
- `POST /workspace/validate` - Validate a saved session before restoring it.

To try the API interactively, start the local server and visit
<http://127.0.0.1:8000/docs>.

## Testing

Run the automated tests from PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests cover API responses, note parsing, audit summaries, and saved-session
validation.

## Deployment Instructions (Render)

To deploy a copy on Render, connect the repository to a new web service and use:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Deploy the service and open the URL Render provides. No database is required.

## Known Issues and Limits

- The checklists are simulated, not official Medicare policies or coverage rules.
- The app checks specific labeled fields and can miss information in other formats.
- It does not diagnose patients, authenticate signatures, review actual claims,
  or make care or coverage decisions.
- Refreshing or closing the tab clears unsaved work. Exported session files are
  not encrypted.
- Use synthetic information only; never enter real patient records.

## Troubleshooting and Support

- **PowerShell blocks activation:** Use the direct `.\.venv\Scripts\python.exe`
  commands above; activation is not required.
- **The server fails to start:** Confirm that dependencies installed. If port
  8000 is busy, add `--port 8001` to the Uvicorn command and open
  <http://127.0.0.1:8001/>.
- **A note needs review:** Try a sample note and check that its diagnosis and
  procedure match. The app recognizes only certain labeled fields.
- **Work is missing:** Import a previously exported session file from
  **Corrective Plan**. Audit report exports cannot restore a session.

## Ideas for Later

- Add more sample checklists and note formats.
- Improve accessibility and usability.
- Explore secure accounts and storage if online saving becomes necessary.
- Add expert-reviewed, up-to-date sources only if the project expands beyond
  simulated examples.