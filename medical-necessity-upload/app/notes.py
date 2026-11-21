import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models import OverallResult

EvidenceStatus = Literal["MET", "NOT_MET", "REVIEW_REQUIRED"]


class NoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field(min_length=1, max_length=20000)
    procedure: str = Field(min_length=1, max_length=20)
    confirmed_diagnosis: str | None = Field(default=None, min_length=1, max_length=20)

    @field_validator("note", "procedure", "confirmed_diagnosis", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class NoteCriterion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    kind: Literal["diagnosis", "pattern", "grade"]
    fields: list[str] = Field(default_factory=list)
    positive: str | None = None
    negative: str | None = None
    minimum_grade: int | None = Field(default=None, ge=0, le=5)

    @model_validator(mode="after")
    def validate_evaluator(self) -> "NoteCriterion":
        if self.kind != "diagnosis" and not self.fields:
            raise ValueError("Evidence criteria need at least one labeled note field.")
        if self.kind == "pattern":
            if not self.positive or not self.negative:
                raise ValueError("Pattern criteria require affirmative and negative expressions.")
            try:
                re.compile(self.positive)
                re.compile(self.negative)
            except re.error as error:
                raise ValueError(f"Invalid criterion expression: {error}") from error
        if self.kind == "grade" and self.minimum_grade is None:
            raise ValueError("Grade criteria require a minimum grade.")
        return self


class SupportedDiagnosis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1)
    label: str = Field(min_length=1)


class NotePolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_id: str
    policy_name: str
    version: str
    jurisdiction: str
    source: str
    procedure: str
    diagnoses: list[SupportedDiagnosis] = Field(min_length=1)
    criteria: list[NoteCriterion] = Field(min_length=1)
    limitations: list[str] = Field(min_length=1)
    example_note: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_policy(self) -> "NotePolicy":
        ids = [item.id for item in self.criteria]
        codes = [item.code for item in self.diagnoses]
        if len(set(ids)) != len(ids) or len(set(codes)) != len(codes):
            raise ValueError("Policy criterion IDs and diagnosis codes must be unique.")
        if sum(item.kind == "diagnosis" for item in self.criteria) != 1:
            raise ValueError("Each policy needs exactly one diagnosis-confirmation criterion.")
        return self


def load_note_policies(directory: Path | None = None) -> list[NotePolicy]:
    directory = directory or Path(__file__).parent / "data"
    paths = sorted(directory.glob("*_note_rule.json"))
    if not paths:
        raise ValueError("No note policies are configured.")
    policies = [NotePolicy.model_validate_json(path.read_text(encoding="utf-8")) for path in paths]
    identifiers: set[str] = set()
    matches: set[tuple[str, str]] = set()
    labels: dict[str, str] = {}
    for policy in policies:
        if policy.policy_id in identifiers:
            raise ValueError("Duplicate note policy ID.")
        identifiers.add(policy.policy_id)
        for diagnosis in policy.diagnoses:
            key = (policy.procedure, diagnosis.code)
            if key in matches:
                raise ValueError("Ambiguous procedure/diagnosis policy mapping.")
            matches.add(key)
            if diagnosis.code in labels and labels[diagnosis.code] != diagnosis.label:
                raise ValueError("Conflicting labels for the same diagnosis code.")
            labels[diagnosis.code] = diagnosis.label
    return policies


NOTE_POLICIES = load_note_policies()
DIAGNOSIS_LABELS = {
    item.code: item.label for policy in NOTE_POLICIES for item in policy.diagnoses
}
WARNINGS = [
    "Use made-up notes only. Do not enter real patient information.",
    "The app looks for specific text; it does not diagnose patients or assign codes. Confirm each code it finds.",
    "These made-up checklists are not real Medicare policies and do not determine Medicare coverage.",
    "Signature text is not proof of identity or a verified, legally valid signature.",
    "The app checks only the supported labeled fields. Review missing, conflicting, or unrecognized "
    "information yourself. The server does not save notes or send them to an outside AI service. "
    "Audit notes stay in this tab until you refresh or close it.",
]


class DiagnosisCandidate(BaseModel):
    code: str
    label: str
    evidence: list[str]


class CriterionResult(BaseModel):
    id: str
    label: str
    status: EvidenceStatus
    evidence: list[str]
    explanation: str


class NoteResponse(BaseModel):
    procedure: str
    diagnoses: list[DiagnosisCandidate]
    confirmed_diagnosis: str | None
    policy: NotePolicy | None
    checklist: list[CriterionResult]
    overall_result: OverallResult
    explanation: str
    warnings: list[str]


class NoteConfirmationError(ValueError):
    pass


def field_values(note: str, labels: list[str]) -> list[str]:
    label_pattern = "|".join(re.escape(label) for label in labels)
    values = re.findall(rf"(?im)^[ \t]*(?:{label_pattern})[ \t]*:[ \t]*([^\r\n]+)", note)
    return [value.strip() for value in values if value.strip()]


def extract_diagnoses(note: str) -> list[DiagnosisCandidate]:
    evidence_by_code: dict[str, list[str]] = {}
    excluded_codes: set[str] = set()
    for value in field_values(note, ["Diagnosis", "Diagnoses"]):
        codes = re.findall(
            r"\b[A-TV-Z]\d[A-Z0-9](?:\.[A-Z0-9]{1,4})?\b(?![A-Z0-9.])", value.upper()
        )
        # A recognized name may itself include "without"; preserve surrounding negation.
        context = value
        named_codes = []
        for code, label in DIAGNOSIS_LABELS.items():
            context, count = re.subn(re.escape(label), "", context, flags=re.IGNORECASE)
            if count:
                named_codes.append(code)
        if re.search(
            r"\b(no|not|without|denies|history|historical|possible|suspected|rule out|resolved)\b",
            context, re.IGNORECASE,
        ):
            excluded_codes.update(codes + named_codes)
            continue
        if not codes:
            codes = [
                code for code in named_codes
                if re.fullmatch(re.escape(DIAGNOSIS_LABELS[code]) + r"[.]?", value, re.IGNORECASE)
            ]
        for code in dict.fromkeys(codes):
            evidence_by_code.setdefault(code, []).append(value)
    return [
        DiagnosisCandidate(
            code=code,
            label=DIAGNOSIS_LABELS.get(
                code, "Diagnosis code with no matching practice label; review the code yourself"
            ),
            evidence=evidence,
        )
        for code, evidence in evidence_by_code.items() if code not in excluded_codes
    ]


def classify_field(values: list[str], positive: str, negative: str) -> EvidenceStatus:
    statuses: set[EvidenceStatus] = set()
    for value in values:
        if re.fullmatch(negative, value, re.IGNORECASE):
            statuses.add("NOT_MET")
        elif re.fullmatch(positive, value, re.IGNORECASE):
            statuses.add("MET")
        else:
            statuses.add("REVIEW_REQUIRED")
    return next(iter(statuses)) if len(statuses) == 1 else "REVIEW_REQUIRED"


def evaluate_criterion(
    criterion: NoteCriterion, request: NoteRequest, diagnosis: DiagnosisCandidate
) -> CriterionResult:
    evidence = field_values(request.note, criterion.fields) if criterion.fields else []
    status: EvidenceStatus = "REVIEW_REQUIRED"
    if criterion.kind == "diagnosis":
        evidence = diagnosis.evidence
        status = "MET" if request.confirmed_diagnosis else "REVIEW_REQUIRED"
    elif criterion.kind == "pattern":
        assert criterion.positive is not None and criterion.negative is not None
        status = classify_field(evidence, criterion.positive, criterion.negative)
    elif criterion.kind == "grade" and len(set(evidence)) == 1:
        match = re.fullmatch(r"(?:Grade\s+)?(0|[1-5]|I{1,3}|IV|V)[.]?", evidence[0], re.IGNORECASE)
        if match:
            token = match[1].upper()
            number = int(token) if token.isdigit() else {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}[token]
            assert criterion.minimum_grade is not None
            status = "MET" if number >= criterion.minimum_grade else "NOT_MET"
    explanations = {
        "MET": "The note contains information that matches this practice item.",
        "NOT_MET": "The information in the note does not meet this practice item.",
        "REVIEW_REQUIRED": "Information is missing, conflicting, or not recognized. Check the note.",
    }
    return CriterionResult(
        id=criterion.id, label=criterion.label, status=status, evidence=evidence,
        explanation=(
            "Confirm the diagnosis found in the note before checking it."
            if criterion.kind == "diagnosis" and not request.confirmed_diagnosis
            else explanations[status]
        ),
    )


def evaluate_note(request: NoteRequest) -> NoteResponse:
    diagnoses = extract_diagnoses(request.note)
    candidates = {candidate.code: candidate for candidate in diagnoses}
    selected = request.confirmed_diagnosis
    if selected and selected not in candidates:
        raise NoteConfirmationError(
            "Confirm a diagnosis found in this note. Check the note again after editing it."
        )
    conflict = any(value != request.procedure for value in field_values(request.note, ["CPT"]))
    matches = [
        (policy, diagnosis.code)
        for policy in NOTE_POLICIES if policy.procedure == request.procedure
        for diagnosis in policy.diagnoses
        if diagnosis.code in candidates and (not selected or diagnosis.code == selected)
    ]
    if conflict or len(matches) != 1:
        return NoteResponse(
            procedure=request.procedure, diagnoses=diagnoses, confirmed_diagnosis=selected,
            policy=None, checklist=[], overall_result=OverallResult.REVIEW_REQUIRED,
            explanation=(
                "The selected procedure conflicts with the CPT code in the note. Check the procedure."
                if conflict else
                "No single practice checklist matches this procedure and the diagnosis in the note. "
                "Confirm a supported diagnosis. No match does not mean the service is not covered."
            ), warnings=WARNINGS,
        )
    policy, code = matches[0]
    checklist = [evaluate_criterion(item, request, candidates[code]) for item in policy.criteria]
    result = OverallResult.REVIEW_REQUIRED
    if selected:
        if any(item.status == "NOT_MET" for item in checklist):
            result = OverallResult.FAIL
        elif all(item.status == "MET" for item in checklist):
            result = OverallResult.PASS
    explanations = {
        OverallResult.PASS: "All practice checklist items match fields in the note. "
        "This does not determine coverage or verify a signature.",
        OverallResult.FAIL: "At least one practice checklist item was not met. "
        "Review each item; this does not mean Medicare will not cover the service.",
        OverallResult.REVIEW_REQUIRED: "Confirm the diagnosis and check any missing or unclear information. "
        "The app cannot give a final practice result yet.",
    }
    return NoteResponse(
        procedure=request.procedure, diagnoses=diagnoses, confirmed_diagnosis=selected,
        policy=policy, checklist=checklist, overall_result=result,
        explanation=explanations[result], warnings=[*WARNINGS, *policy.limitations],
    )
