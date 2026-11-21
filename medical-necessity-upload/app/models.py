from datetime import date
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CoverageStatus(str, Enum):
    COVERED = "COVERED"
    NOT_COVERED = "NOT_COVERED"
    UNKNOWN = "UNKNOWN"


class OverallResult(str, Enum):
    PASS = "PASS"
    CONDITIONAL_PASS = "CONDITIONAL_PASS"
    FAIL = "FAIL"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    UNDETERMINED = "UNDETERMINED"


class DocumentationElement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    label: str = Field(min_length=1)


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_name: str
    policy_id: str
    version: str
    effective_date: date
    jurisdiction: str
    cpt_code: str
    covered_dx: list[str]
    non_covered_dx: list[str]
    required_elements: list[DocumentationElement]


class CheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cpt: str = Field(min_length=1, max_length=20)
    icd10: str = Field(min_length=1, max_length=20)
    documentation: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("cpt", "icd10")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("documentation")
    @classmethod
    def normalize_documentation(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.strip().upper() for value in values if value.strip()))


class RuleSummary(BaseModel):
    cpt_code: str
    policy_name: str
    policy_id: str
    version: str
    effective_date: date
    jurisdiction: str


class CheckResponse(BaseModel):
    cpt: str
    icd10: str
    coverage_status: CoverageStatus
    overall_result: OverallResult
    risk_level: RiskLevel
    required_elements: list[DocumentationElement]
    provided_elements: list[DocumentationElement]
    missing_elements: list[DocumentationElement]
    policy: RuleSummary | None
    explanation: str
    disclaimer: str
