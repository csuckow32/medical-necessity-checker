# Medical Necessity Checker

### Capstone Project

This is a capstone project. It is a small demo for practicing how
to review made-up provider notes with two example checklists. The checklists are
not real coverage rules.

- **Live demo:** [medical-necessity-checker.onrender.com](https://medical-necessity-checker.onrender.com/)
- **GitHub repository:** [csuckow32/medical-necessity-checker](https://github.com/csuckow32/medical-necessity-checker)

## Project Scope

The goal is to give users a simple way to practice reviewing made-up provider
notes with example documentation checklists.

- **Included:** finding supported diagnoses, checking note details, summarizing
  practice visits, viewing results, making an improvement plan, and saving or
  restoring work.
- **Not included:** real coverage decisions, diagnosis or care advice, billing
  review, real patient information, user accounts, or online data storage.

## What It Can Do

- Find diagnosis codes written in a note.
- Check a note against an example checklist.
- Summarize results from several made-up visits.
- View pass rates and items that need review.
- Make an improvement plan with tasks and due dates.
- Save work to a file and restore it later.
- Print or download summaries.

## Technology Stack

- **Backend:** Python, FastAPI, Pydantic
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** Pytest, HTTPX
- **Hosting:** Render
- **Code repository:** GitHub

## Installation

Requires Python 3.10 or newer. In PowerShell, open the project folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/> to use the app. Press `Ctrl+C` in the terminal to
stop it. To run the tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## User Guide

1. Open **Checker** and select a sample note, or paste fictional note text.
2. Review and confirm the diagnosis found in the note.
3. Check the results and add the note to the visit list if you want to include it
   in a summary.
4. Open **Audit Summary** to review several visits. Use **Dashboard** to see
   results and **Improvement Plan** to set tasks.
5. Save your work to a file before leaving the page. Choose that file later to
   restore your work.

Use fictional information only. Saved work files include note text and are not
password-protected.

## Technical Documentation

The browser sends notes and visits to the FastAPI app. Example checklists are
stored in JSON files. The app looks for certain labels in a note and makes
summaries from the visits. Notes are not saved in a database.

| File or folder | What it does |
| --- | --- |
| `app/main.py` | Starts the FastAPI app and defines its web routes. |
| `app/notes.py` | Finds supported diagnoses and checks note details. |
| `app/rules.py` | Loads and checks the example rules. |
| `app/audit.py` | Creates summaries from the submitted visits. |
| `app/workspace.py` | Checks saved work files before they are restored. |
| `app/models.py` | Defines the data used by the app. |
| `app/service.py` | Runs the simple checklist check. |
| `app/data/` | Contains the example rule files. |
| `app/static/` | Contains the pages, styles, and browser scripts. |
| `tests/` | Contains the automated tests. |

## API Documentation

- `GET /health` - Check whether the app is running.
- `GET /rules` and `GET /note-policies` - View the example checklists.
- `GET /rules/{procedure}` - Get one example checklist.
- `POST /check` - Check selected items against the simple example checklist.
- `POST /notes/analyze` - Find a supported diagnosis and review a note.
- `POST /audits/report` - Create a summary from fictional visits.
- `POST /workspace/validate` - Check a saved work file before restoring it.

To try the API routes, start the app and open
<http://127.0.0.1:8000/docs>.

## Testing

Run the automated tests with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests cover API responses, note checks, visit summaries, and saved-work
validation.

## Deployment Instructions (Render)

The live demo is hosted on Render. To deploy a copy, connect this GitHub
repository to a new Render web service and use:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Deploy the service, then open the web address Render provides. No database
setup is needed.

## Known Issues and Limits

- The examples are made up and are not Medicare rules or coverage decisions.
- The app checks only certain labeled note details; it may miss information.
- It does not diagnose, verify signatures, review bills, or make care decisions.
- Work stays in the current browser tab until saved to a file. There is no login
  or database, and saved files are not encrypted.
- Use made-up information only. Never enter real patient information.

## Troubleshooting and Support

- **PowerShell will not activate the environment:** Use the direct
  `.\.venv\Scripts\python.exe` commands above; activation is not required.
- **The app will not start:** Confirm that dependencies installed successfully.
  If port 8000 is already in use, add `--port 8001` to the Uvicorn command and
  open <http://127.0.0.1:8001/>.
- **A note needs review:** The app recognizes only certain labeled fields. Try a
  sample note and check that the diagnosis and procedure match.
- **Work is missing:** Work is not saved automatically. Restore a saved work
  file if you exported one earlier.

## Ideas for Later

- Add more example checklists and note formats.
- Improve accessibility and test the app with more users.
- Explore secure accounts and storage if saving work online becomes a
  requirement.
- Add expert-reviewed, up-to-date sources only if the project expands beyond
  fictional educational examples.
