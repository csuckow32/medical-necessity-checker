import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.notes import NOTE_POLICIES, NotePolicy, NoteRequest, evaluate_note, load_note_policies

client = TestClient(app)
DEXA = next(policy for policy in NOTE_POLICIES if policy.procedure == "77080")
HBOT = next(policy for policy in NOTE_POLICIES if policy.procedure == "99183")


def analyze(note: str | None = None, **changes: object) -> dict:
    response = client.post("/notes/analyze", json={
        "note": note or DEXA.example_note,
        "procedure": "77080",
        "confirmed_diagnosis": "M81.0",
        **changes,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_catalog_provides_both_policies_and_examples() -> None:
    response = client.get("/note-policies")
    assert response.status_code == 200
    policies = response.json()
    assert {item["procedure"] for item in policies} == {"99183", "77080"}
    assert all(item["criteria"] and item["example_note"] and item["limitations"] for item in policies)


def test_dexa_full_name_with_without_is_not_mistaken_for_negation() -> None:
    data = analyze()
    assert data["overall_result"] == "PASS"
    assert data["policy"]["policy_id"] == DEXA.policy_id
    assert len(data["checklist"]) == 6
    assert all(item["status"] == "MET" for item in data["checklist"])
    assert "M81.0" in [item["code"] for item in data["diagnoses"]]
    assert any("fictional classroom rule" in warning for warning in data["warnings"])


def test_dexa_needs_confirmation() -> None:
    assert analyze(confirmed_diagnosis=None)["overall_result"] == "REVIEW_REQUIRED"


@pytest.mark.parametrize("old,new,criterion,status", [
    ("No DEXA in the past 2 years", "Repeat DEXA too soon", "interval", "NOT_MET"),
    ("No DEXA in the past 2 years", "DEXA within the past 2 years", "interval", "NOT_MET"),
    ("No DEXA in the past 2 years", "Unsure", "interval", "REVIEW_REQUIRED"),
    ("DEXA indication: Documented", "DEXA indication: Screening without risk factors", "indication", "NOT_MET"),
    ("Osteoporosis risk factors: Documented", "Osteoporosis risk factors: No risk factors", "risk_factors", "NOT_MET"),
    ("Provider interpretation: Documented", "Provider interpretation: Pending", "interpretation", "NOT_MET"),
    ("Provider Signature: Dr. Example", "", "signature", "REVIEW_REQUIRED"),
    ("Provider interpretation: Documented", "", "interpretation", "REVIEW_REQUIRED"),
])
def test_dexa_negative_missing_and_unknown_evidence(old: str, new: str, criterion: str, status: str) -> None:
    data = analyze(DEXA.example_note.replace(old, new))
    result = next(item for item in data["checklist"] if item["id"] == criterion)
    assert result["status"] == status
    assert data["overall_result"] == ("FAIL" if status == "NOT_MET" else "REVIEW_REQUIRED")


@pytest.mark.parametrize("prefix", ["No ", "History of ", "Possible ", "Rule out "])
def test_dexa_surrounding_negation_and_uncertainty_still_exclude_diagnosis(prefix: str) -> None:
    note = DEXA.example_note.replace("Diagnosis: M81.0", f"Diagnosis: {prefix}M81.0")
    data = analyze(note, confirmed_diagnosis=None)
    assert data["diagnoses"] == []
    assert data["policy"] is None


def test_dexa_name_without_code_can_be_matched_exactly() -> None:
    data = analyze(DEXA.example_note.replace("M81.0 - ", ""))
    assert data["overall_result"] == "PASS"


def test_conflicting_interval_fields_require_review_not_pass() -> None:
    data = analyze(DEXA.example_note + "\nPrior Testing: Repeat DEXA too soon")
    assert data["overall_result"] == "REVIEW_REQUIRED"


def test_cross_policy_diagnosis_does_not_match() -> None:
    data = analyze(DEXA.example_note.replace("CPT: 77080", "CPT: 99183"), procedure="99183")
    assert data["policy"] is None
    assert data["overall_result"] == "REVIEW_REQUIRED"


def audit_rows() -> list[dict]:
    return [
        {
            "encounter_id": identifier, "service_date": "2026-08-01",
            "procedure": procedure, "confirmed_diagnosis": code, "note": note,
        }
        for identifier, procedure, code, note in [
            ("HBOT", "99183", "E11.621", HBOT.example_note),
            ("DEXA-PASS", "77080", "M81.0", DEXA.example_note),
            ("DEXA-FAIL", "77080", "M81.0",
             DEXA.example_note.replace("No DEXA in the past 2 years", "Repeat DEXA too soon")),
            ("UNKNOWN", "99999", "M81.0", DEXA.example_note.replace("77080", "99999")),
        ]
    ]


def audit_input() -> dict:
    return {
        "auditor": "Synthetic reviewer", "period_start": "2026-07-01",
        "period_end": "2026-09-30", "encounters": audit_rows(),
    }


def test_mixed_audit_uses_policy_scoped_criteria_and_explicit_unmatched_count() -> None:
    response = client.post("/audits/report", json=audit_input())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["sample_size"] == 4
    assert (data["pass_count"], data["fail_count"], data["review_count"]) == (1, 2, 1)
    assert data["compliance_rate"] == 25
    assert data["unmatched_count"] == 1
    assert data["rubric"] is None
    assert {policy["policy_id"] for policy in data["rubrics"]} == {HBOT.policy_id, DEXA.policy_id}
    assert len(data["criteria"]) == 15
    for item in data["criteria"]:
        assert item["denominator"] == (1 if item["policy_id"] == HBOT.policy_id else 2)
        assert item["met"] + item["not_met"] + item["review_required"] == item["denominator"]
    interval = next(item for item in data["criteria"] if item["id"] == "interval")
    assert interval["rate"] == 50
    assert interval["not_met"] == 1
    assert "wagner" not in {item["id"] for item in data["rows"][1]["analysis"]["checklist"]}


def test_unmatched_only_sample_has_no_invented_category_rates() -> None:
    request = audit_input()
    request["encounters"] = [audit_rows()[-1]]
    data = client.post("/audits/report", json=request).json()
    assert data["criteria"] == []
    assert data["rubrics"] == []
    assert data["rubric"] is None
    assert data["unmatched_count"] == data["review_count"] == 1
    assert data["compliance_rate"] == 0


def test_mixed_workspace_roundtrip_recomputes_both_policies() -> None:
    workspace = {
        "format": "synthetic-hbot-workspace-v1",  # Existing export format remains compatible.
        "audit": audit_input(),
        "cap": {
            "start_date": "2026-10-18", "target": 95,
            "actions": [{"action": "Review both rubrics", "owner": "Compliance",
                         "deadline": "2026-11-01", "status": "In progress"}],
        },
    }
    response = client.post("/workspace/validate", json=workspace)
    assert response.status_code == 200, response.text
    assert response.json() == workspace
    restored = client.post("/audits/report", json=response.json()["audit"]).json()
    assert restored["compliance_rate"] == 25
    assert len(restored["rubrics"]) == 2


def test_engine_accepts_a_third_policy_using_only_existing_data_operators(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.notes as notes

    raw = DEXA.model_dump()
    raw.update(policy_id="SYNTHETIC-THIRD", procedure="DEMO-003")
    raw["criteria"][1]["positive"] = "present"
    policy = NotePolicy.model_validate(raw)
    monkeypatch.setattr(notes, "NOTE_POLICIES", [*NOTE_POLICIES, policy])
    request = NoteRequest(
        procedure="DEMO-003", confirmed_diagnosis="M81.0",
        note=DEXA.example_note.replace("77080", "DEMO-003").replace(
            "DEXA indication: Documented", "DEXA indication: Present"
        ),
    )
    result = evaluate_note(request)
    assert result.overall_result == "PASS"
    assert result.policy is not None and result.policy.policy_id == "SYNTHETIC-THIRD"


@pytest.mark.parametrize("mutation", ["duplicate-id", "invalid-regex", "missing-pattern", "missing-grade", "unknown-kind"])
def test_invalid_policy_data_fails_explicitly(mutation: str) -> None:
    raw = HBOT.model_dump()
    if mutation == "duplicate-id":
        raw["criteria"][1]["id"] = "diagnosis"
    elif mutation == "invalid-regex":
        raw["criteria"][2]["positive"] = "["
    elif mutation == "missing-pattern":
        raw["criteria"][2]["positive"] = None
    elif mutation == "missing-grade":
        raw["criteria"][1]["minimum_grade"] = None
    else:
        raw["criteria"][1]["kind"] = "unsupported"
    with pytest.raises(ValidationError):
        NotePolicy.model_validate(raw)


def test_policy_loader_rejects_duplicate_mappings(tmp_path: Path) -> None:
    first = DEXA.model_dump()
    second = {**first, "policy_id": "ANOTHER-DEXA"}
    for name, raw in [("first", first), ("second", second)]:
        (tmp_path / f"{name}_note_rule.json").write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="Ambiguous"):
        load_note_policies(tmp_path)


def test_empty_policy_directory_fails_explicitly(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="No note policies"):
        load_note_policies(tmp_path)
