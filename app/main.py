from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.audit import AuditReport, AuditRequest, build_audit_report
from app.models import CheckRequest, CheckResponse, Rule, RuleSummary
from app.notes import NOTE_POLICIES, NoteConfirmationError, NotePolicy, NoteRequest, NoteResponse, evaluate_note
from app.rules import RULES
from app.service import evaluate
from app.workspace import TeachingWorkspace

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="ComplyLoop Audit Tool",
    description=(
        "Capstone demo for checking simulated notes against example checklists."
    ),
    version="0.1.0",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
@app.get("/provider-note-review", include_in_schema=False)
@app.get("/audit", include_in_schema=False)
@app.get("/cap", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/checker", include_in_schema=False)
def legacy_checker() -> RedirectResponse:
    return RedirectResponse("/provider-note-review", status_code=307)


@app.get("/dashboard", include_in_schema=False)
def legacy_dashboard() -> RedirectResponse:
    return RedirectResponse("/", status_code=307)


@app.get("/health")
@app.get("/status")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/rules", response_model=list[RuleSummary])
def list_rules() -> list[RuleSummary]:
    return [
        RuleSummary(
            cpt_code=rule.cpt_code,
            policy_name=rule.policy_name,
            policy_id=rule.policy_id,
            version=rule.version,
            effective_date=rule.effective_date,
            jurisdiction=rule.jurisdiction,
        )
        for rule in RULES.values()
    ]


@app.get("/rules/{cpt}", response_model=Rule)
@app.get("/lcd/{cpt}", response_model=Rule)
def get_rule(cpt: str) -> Rule:
    rule = RULES.get(cpt.strip().upper())
    if rule is None:
        raise HTTPException(status_code=404, detail="No example checklist found for this procedure.")
    return rule


@app.post("/check", response_model=CheckResponse)
def check_medical_necessity(request: CheckRequest) -> CheckResponse:
    return evaluate(request, RULES.get(request.cpt))


@app.post("/notes/analyze", response_model=NoteResponse)
def analyze_provider_note(request: NoteRequest) -> NoteResponse:
    try:
        return evaluate_note(request)
    except NoteConfirmationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/note-policies", response_model=list[NotePolicy])
def list_note_policies() -> list[NotePolicy]:
    return NOTE_POLICIES


@app.post("/audits/report", response_model=AuditReport)
def create_audit_report(request: AuditRequest) -> AuditReport:
    try:
        return build_audit_report(request)
    except NoteConfirmationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/workspace/validate", response_model=TeachingWorkspace)
def validate_workspace(request: TeachingWorkspace) -> TeachingWorkspace:
    try:
        build_audit_report(request.audit)
    except NoteConfirmationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return request
