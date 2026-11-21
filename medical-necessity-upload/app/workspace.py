from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.audit import AuditRequest


class CorrectiveAction(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    action: str = Field(min_length=1, max_length=200)
    owner: str = Field(min_length=1, max_length=100)
    deadline: date
    status: Literal["Not started", "Scheduled", "In progress", "Completed"]


class CorrectivePlan(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    start_date: date
    target: float = Field(ge=0, le=100)
    actions: list[CorrectiveAction] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def validate_deadlines(self) -> "CorrectivePlan":
        if any(item.deadline < self.start_date for item in self.actions):
            raise ValueError("Action deadlines must not precede the CAP start date.")
        return self


class TeachingWorkspace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["synthetic-hbot-workspace-v1"]
    audit: AuditRequest
    cap: CorrectivePlan
