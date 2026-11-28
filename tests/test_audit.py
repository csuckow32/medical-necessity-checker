from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
NOTE = """CPT: 99183
Diagnosis: E11.621
Wagner Classification: Grade III
Standard wound therapy: Failed
HBOT treatment plan: Documented
Physician supervision: Documented
Session details: ATA 2.0; duration 90 minutes
Weekly wound reassessment: Documented
Billing review: Verified
Signed by: Dr. Example
"""


def encounter(identifier: str, note: str = NOTE) -> dict:
    return {
        "encounter_id": identifier,
        "service_date": "2026-08-01",
        "note": note,
        "procedure": "99183",
        "confirmed_diagnosis": "E11.621",
    }


def payload(rows: list[dict]) -> dict:
    return {
        "auditor": "Synthetic auditor",
        "period_start": "2026-07-01",
        "period_end": "2026-09-30",
        "encounters": rows,
    }


def test_ten_encounters_produce_consistent_seventy_percent_report() -> None:
    rows = [encounter(f"DEMO-{index}") for index in range(10)]
    for index in range(3):
        rows[index]["note"] = NOTE.replace("Grade III", "Grade II")
    rows[0]["note"] = rows[0]["note"].replace("supervision: Documented", "supervision: Not documented")
    for index in range(2):
        rows[index]["note"] = rows[index]["note"].replace(
            "reassessment: Documented", "reassessment: Not documented"
        )
    rows[0]["note"] = rows[0]["note"].replace("review: Verified", "review: Incorrect")
    rows[1]["note"] = rows[1]["note"].replace("therapy: Failed", "therapy: Not tried")
    response = client.post("/audits/report", json=payload(rows))
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["sample_size"] == 10
    assert (data["pass_count"], data["fail_count"], data["review_count"]) == (7, 3, 0)
    assert data["compliance_rate"] == 70
    assert "7 passed, 3 did not pass, and 0 require review" in data["executive_summary"]
    assert "70.00% (7 of 10 encounters)" in data["executive_summary"]
    assert "0 encounters did not match" in data["executive_summary"]
    rates = {item["id"]: item for item in data["criteria"]}
    assert rates["diagnosis"]["rate"] == 100
    assert rates["wagner"]["rate"] == 70
    assert rates["therapy"]["rate"] == 90
    assert rates["plan"]["rate"] == 100
    assert rates["supervision"]["rate"] == 90
    assert rates["session"]["rate"] == 100
    assert rates["reassessment"]["rate"] == 80
    assert rates["billing"]["rate"] == 90
    assert data["risk_level"] == "NOT_ASSESSED"
    assert data["rubric"]["version"] == "2.0.0"
    finding = next(item for item in data["findings"] if item["criterion_id"] == "wagner")
    assert finding["not_met_encounters"] == ["DEMO-0", "DEMO-1", "DEMO-2"]
    assert "note" not in data["rows"][0]
    assert data["rows"][0]["analysis"]["checklist"][1]["evidence"] == ["Grade II"]


def test_review_and_unsupported_rows_stay_in_denominator() -> None:
    rows = [
        encounter("PASS"),
        encounter("REVIEW", NOTE.replace("Weekly wound reassessment: Documented", "")),
        encounter("UNSUPPORTED", NOTE.replace("99183", "99999")),
    ]
    rows[2]["procedure"] = "99999"
    data = client.post("/audits/report", json=payload(rows)).json()
    assert data["sample_size"] == 3
    assert data["compliance_rate"] == 33.33
    assert (data["pass_count"], data["fail_count"], data["review_count"]) == (1, 0, 2)
    rates = {item["id"]: item for item in data["criteria"]}
    assert rates["reassessment"]["review_required"] == 1
    assert rates["diagnosis"]["review_required"] == 0
    assert data["unmatched_count"] == 1
    assert "1 passed, 0 did not pass, and 2 require review" in data["executive_summary"]
    assert "33.33% (1 of 3 encounters)" in data["executive_summary"]
    assert "1 encounter did not match a checklist" in data["executive_summary"]
    assert "included in the review count and total" in data["executive_summary"]
    assert all(item["denominator"] == 2 for item in data["criteria"])
    assert all(
        item["met"] + item["not_met"] + item["review_required"] == item["denominator"]
        for item in data["criteria"]
    )


def test_unmet_and_unknown_criteria_are_both_reported() -> None:
    note = NOTE.replace("Grade III", "Grade II").replace("Billing review: Verified", "")
    data = client.post("/audits/report", json=payload([encounter("DEMO", note)])).json()
    assert data["fail_count"] == 1
    billing = next(item for item in data["findings"] if item["criterion_id"] == "billing")
    assert billing["review_encounters"] == ["DEMO"]


@pytest.mark.parametrize("change", [
    {"encounters": []},
    {"encounters": [encounter("DEMO"), encounter("demo")]},
    {"encounters": [encounter(f"DEMO-{i}") for i in range(101)]},
    {"period_end": "2026-06-01"},
    {"period_start": "2026-09-01"},
    {"auditor": "   "},
])
def test_invalid_audit_inputs_rejected(change: dict) -> None:
    request = payload([encounter("DEMO")])
    request.update(deepcopy(change))
    assert client.post("/audits/report", json=request).status_code == 422


@pytest.mark.parametrize("change", [
    {"confirmed_diagnosis": None},
    {"confirmed_diagnosis": "I96"},
    {"encounter_id": " "},
    {"service_date": "not-a-date"},
    {"overall_result": "PASS"},  # Scores cannot be submitted by the browser.
])
def test_unconfirmed_or_forged_encounters_are_rejected(change: dict) -> None:
    row = encounter("DEMO")
    row.update(change)
    assert client.post("/audits/report", json=payload([row])).status_code == 422
