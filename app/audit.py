from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models import OverallResult
from app.notes import (
    WARNINGS,
    NotePolicy,
    NoteRequest,
    NoteResponse,
    evaluate_note,
)


class AuditEncounter(NoteRequest):
    encounter_id: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    service_date: date
    confirmed_diagnosis: str = Field(min_length=1, max_length=20)


class AuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    auditor: str = Field(min_length=1, max_length=100)
    period_start: date
    period_end: date
    encounters: list[AuditEncounter] = Field(min_length=1, max_length=100)

    @field_validator("auditor", mode="before")
    @classmethod
    def strip_auditor(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_sample(self) -> "AuditRequest":
        if self.period_end < self.period_start:
            raise ValueError("The last visit date must be on or after the first visit date.")
        identifiers = [item.encounter_id.upper() for item in self.encounters]
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("Each visit needs a different name or ID.")
        if any(
            not self.period_start <= item.service_date <= self.period_end
            for item in self.encounters
        ):
            raise ValueError("Each visit date must be between the first and last visit dates.")
        return self


class AuditRow(BaseModel):
    encounter_id: str
    service_date: date
    analysis: NoteResponse


class CriterionRate(BaseModel):
    policy_id: str
    id: str
    label: str
    met: int
    not_met: int
    review_required: int
    denominator: int
    rate: float


class AuditFinding(BaseModel):
    policy_id: str
    criterion_id: str
    label: str
    not_met_encounters: list[str]
    review_encounters: list[str]
    recommendation: str


class AuditReport(BaseModel):
    auditor: str
    period_start: date
    period_end: date
    report_date: date
    rubric: NotePolicy | None
    rubrics: list[NotePolicy]
    unmatched_count: int
    sample_size: int
    pass_count: int
    fail_count: int
    review_count: int
    compliance_rate: float
    risk_level: Literal["NOT_ASSESSED"]
    executive_summary: str
    criteria: list[CriterionRate]
    findings: list[AuditFinding]
    rows: list[AuditRow]
    warnings: list[str]


def build_audit_report(request: AuditRequest) -> AuditReport:
    rows = [
        AuditRow(
            encounter_id=item.encounter_id,
            service_date=item.service_date,
            analysis=evaluate_note(item),
        )
        for item in request.encounters
    ]
    total = len(rows)
    passes = sum(row.analysis.overall_result == OverallResult.PASS for row in rows)
    failures = sum(row.analysis.overall_result == OverallResult.FAIL for row in rows)
    reviews = total - passes - failures
    rate = round(passes / total * 100, 2)
    rubrics = list({
        row.analysis.policy.policy_id: row.analysis.policy
        for row in rows if row.analysis.policy is not None
    }.values())
    unmatched = sum(row.analysis.policy is None for row in rows)
    criteria: list[CriterionRate] = []
    findings: list[AuditFinding] = []
    for policy in rubrics:
        applicable_rows = [
            row for row in rows
            if row.analysis.policy is not None
            and row.analysis.policy.policy_id == policy.policy_id
        ]
        denominator = len(applicable_rows)
        for criterion in policy.criteria:
            statuses = {
                row.encounter_id: next(
                    item.status for item in row.analysis.checklist if item.id == criterion.id
                )
                for row in applicable_rows
            }
            unmet = [key for key, value in statuses.items() if value == "NOT_MET"]
            unresolved = [key for key, value in statuses.items() if value == "REVIEW_REQUIRED"]
            met = denominator - len(unmet) - len(unresolved)
            criteria.append(CriterionRate(
                policy_id=policy.policy_id,
                id=criterion.id,
                label=criterion.label,
                met=met,
                not_met=len(unmet),
                review_required=len(unresolved),
                denominator=denominator,
                rate=round(met / denominator * 100, 2),
            ))
            if unmet or unresolved:
                findings.append(AuditFinding(
                    policy_id=policy.policy_id,
                    criterion_id=criterion.id,
                    label=criterion.label,
                    not_met_encounters=unmet,
                    review_encounters=unresolved,
                    recommendation=(
                        "Check the note quotes for these visits. Fix missing or unclear information, "
                        "then check the notes again. For real decisions, check the official rules."
                    ),
                ))
    return AuditReport(
        auditor=request.auditor,
        period_start=request.period_start,
        period_end=request.period_end,
        report_date=date.today(),
        rubric=rubrics[0] if len(rubrics) == 1 else None,
        rubrics=rubrics,
        unmatched_count=unmatched,
        sample_size=total,
        pass_count=passes,
        fail_count=failures,
        review_count=reviews,
        compliance_rate=rate,
        risk_level="NOT_ASSESSED",
        executive_summary=(
            f"The simulated audit includes {total} {'encounter' if total == 1 else 'encounters'} "
            f"and {len(rubrics)} matched {'checklist' if len(rubrics) == 1 else 'checklists'}. "
            f"{passes} passed, {failures} did not pass, and {reviews} require review. "
            f"The simulated pass rate is {rate:.2f}% ({passes} of {total} encounters). "
            f"{unmatched} {'encounter did' if unmatched == 1 else 'encounters did'} not match "
            f"a checklist and {'is' if unmatched == 1 else 'are'} included in the review count and total. "
            "Simulated results do not determine official CMS coverage, reimbursement, "
            "or medical necessity. The app does not rate risk or predict future results."
        ),
        criteria=criteria,
        findings=findings,
        rows=rows,
        warnings=[
            *WARNINGS,
            "The total includes every visit, even those without a matching checklist. "
            "Each checklist item's percentage uses only visits matched to that checklist. "
            "A visit that does not match a checklist is not a coverage denial.",
            *[limitation for policy in rubrics for limitation in policy.limitations],
        ],
    )
