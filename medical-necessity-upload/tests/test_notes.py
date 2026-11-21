import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
PASS_NOTE = """SYNTHETIC CLASSROOM NOTE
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
"""


def analyze(note: str = PASS_NOTE, **overrides: object) -> dict:
    payload = {
        "note": note,
        "procedure": "99183",
        "confirmed_diagnosis": "E11.621",
        **overrides,
    }
    response = client.post("/notes/analyze", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def criterion(data: dict, name: str) -> dict:
    return next(item for item in data["checklist"] if item["id"] == name)


def test_analysis_requires_confirmation_and_includes_evidence() -> None:
    data = analyze(confirmed_diagnosis=None)
    assert data["overall_result"] == "REVIEW_REQUIRED"
    assert data["diagnoses"][0]["code"] == "E11.621"
    assert data["policy"]["policy_id"] == "SYNTHETIC-HBOT-001"
    assert criterion(data, "diagnosis")["status"] == "REVIEW_REQUIRED"
    assert criterion(data, "wagner")["evidence"] == ["Grade III"]


def test_confirmed_complete_note_passes_teaching_checklist() -> None:
    data = analyze()
    assert data["overall_result"] == "PASS"
    assert len(data["checklist"]) == 9
    assert all(item["status"] == "MET" for item in data["checklist"])
    assert any("not proof" in warning for warning in data["warnings"])


def test_grade_two_does_not_pass_from_mentioning_grade_three_threshold() -> None:
    note = PASS_NOTE.replace("Grade III", "Grade II") + (
        "Assessment: Grade II does not meet the Grade III or higher requirement.\n"
    )
    data = analyze(note)
    assert data["overall_result"] == "FAIL"
    assert criterion(data, "wagner")["status"] == "NOT_MET"


def test_not_applicable_supervision_and_not_recommended_plan_fail() -> None:
    note = PASS_NOTE.replace("plan: Documented", "plan: Not recommended").replace(
        "supervision: Documented", "supervision: Not applicable - HBOT not initiated"
    )
    data = analyze(note)
    assert criterion(data, "plan")["status"] == "NOT_MET"
    assert criterion(data, "supervision")["status"] == "NOT_MET"
    assert data["overall_result"] == "FAIL"


@pytest.mark.parametrize(
    "field",
    [
        "Wagner Classification: Grade III",
        "Standard wound therapy: Failed",
        "HBOT treatment plan: Documented",
        "Physician supervision: Documented",
        "Session details: ATA 2.0; duration 90 minutes",
        "Weekly wound reassessment: Documented",
        "Billing review: Verified",
        "Electronically signed by: Dr. Example, DPM",
    ],
)
def test_missing_field_requires_review(field: str) -> None:
    data = analyze(PASS_NOTE.replace(field, ""))
    assert data["overall_result"] == "REVIEW_REQUIRED"


@pytest.mark.parametrize(
    "extra",
    [
        "Wagner Classification: Grade II",
        "Wagner Classification: Grade IV",
        "Standard wound therapy: Improving",
        "Physician supervision: Not documented",
    ],
)
def test_conflicting_fields_require_review(extra: str) -> None:
    data = analyze(PASS_NOTE + extra + "\n")
    assert data["overall_result"] == "REVIEW_REQUIRED"


@pytest.mark.parametrize(
    "diagnosis",
    [
        "No E11.621",
        "Possible E11.621",
        "History of E11.621",
        "Diabetic foot ulcer",  # Not enough information to assign type 2 diabetes code.
        "Unknown condition",
    ],
)
def test_negated_speculative_or_unmapped_text_does_not_create_diagnosis(diagnosis: str) -> None:
    note = PASS_NOTE.replace(
        "E11.621 - Type 2 diabetes mellitus with foot ulcer", diagnosis
    )
    data = analyze(note, confirmed_diagnosis=None)
    assert data["diagnoses"] == []
    assert data["policy"] is None
    assert data["overall_result"] == "REVIEW_REQUIRED"


def test_conflicting_diagnosis_lines_prevent_policy_match() -> None:
    data = analyze(PASS_NOTE + "Diagnosis: No E11.621\n", confirmed_diagnosis=None)
    assert data["diagnoses"] == []
    assert data["policy"] is None
    assert data["overall_result"] == "REVIEW_REQUIRED"


def test_trailing_field_whitespace_does_not_change_result() -> None:
    note = "\n".join(line + "  " for line in PASS_NOTE.splitlines())
    assert analyze(note)["overall_result"] == "PASS"


def test_unknown_explicit_code_is_not_treated_as_noncovered() -> None:
    data = analyze(
        PASS_NOTE.replace("E11.621", "I96"), confirmed_diagnosis="I96"
    )
    assert data["diagnoses"][0]["code"] == "I96"
    assert data["policy"] is None
    assert data["overall_result"] == "REVIEW_REQUIRED"


def test_precise_supported_diagnosis_name_can_be_matched() -> None:
    data = analyze(PASS_NOTE.replace("E11.621 - ", ""))
    assert data["diagnoses"][0]["code"] == "E11.621"


@pytest.mark.parametrize("procedure", ["99999", "DEMO-001"])
def test_unsupported_procedure_returns_review(procedure: str) -> None:
    data = analyze(procedure=procedure)
    assert data["policy"] is None
    assert data["overall_result"] == "REVIEW_REQUIRED"


def test_note_procedure_must_match_selected_procedure() -> None:
    data = analyze(PASS_NOTE.replace("CPT: 99183", "CPT: 99999"))
    assert data["policy"] is None
    assert "conflicts" in data["explanation"]


def test_confirmation_must_be_extracted_from_current_note() -> None:
    response = client.post(
        "/notes/analyze",
        json={"note": "Diagnosis: I96", "procedure": "99183", "confirmed_diagnosis": "E11.621"},
    )
    assert response.status_code == 422
    assert "diagnosis found in this note" in response.json()["detail"]


@pytest.mark.parametrize("note", ["", " \n\t ", "x" * 20001])
def test_invalid_note_lengths_are_rejected(note: str) -> None:
    assert client.post(
        "/notes/analyze", json={"note": note, "procedure": "99183"}
    ).status_code == 422


def test_empty_labeled_field_does_not_capture_next_line() -> None:
    note = PASS_NOTE.replace("Wagner Classification: Grade III", "Wagner Classification:")
    data = analyze(note)
    assert criterion(data, "wagner")["status"] == "REVIEW_REQUIRED"
    assert criterion(data, "wagner")["evidence"] == []


@pytest.mark.parametrize("signature", ["Pending", "Not applicable", "No signature", "Not signed"])
def test_unsigned_marker_is_not_a_signature(signature: str) -> None:
    data = analyze(PASS_NOTE.replace("Dr. Example, DPM", signature))
    assert criterion(data, "signature")["status"] == "NOT_MET"
    assert data["overall_result"] == "FAIL"


def test_unrecognized_prose_is_not_silently_marked_met() -> None:
    data = analyze(PASS_NOTE.replace("therapy: Failed", "therapy: May have failed previously"))
    assert criterion(data, "therapy")["status"] == "REVIEW_REQUIRED"
    assert data["overall_result"] == "REVIEW_REQUIRED"


@pytest.mark.parametrize("session", [
    "ATA 0; duration 90 minutes",
    "ATA 2.0; duration 0 minutes",
    "ATA 2.0",
    "Documented",
    "ATA 2.0; duration -90 minutes",
])
def test_incomplete_or_invalid_session_values_require_review(session: str) -> None:
    data = analyze(PASS_NOTE.replace("ATA 2.0; duration 90 minutes", session))
    assert criterion(data, "session")["status"] == "REVIEW_REQUIRED"
