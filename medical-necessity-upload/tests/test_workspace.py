from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
WORKSPACE = {
    "format": "synthetic-hbot-workspace-v1",
    "audit": {
        "auditor": "Synthetic reviewer",
        "period_start": "2026-07-01",
        "period_end": "2026-09-30",
        "encounters": [{
            "encounter_id": "DEMO-1",
            "service_date": "2026-08-01",
            "note": "Diagnosis: E11.621\nWagner Classification: Grade II",
            "procedure": "99183",
            "confirmed_diagnosis": "E11.621",
        }],
    },
    "cap": {
        "start_date": "2026-10-18",
        "target": 95,
        "actions": [{
            "action": "Provider education",
            "owner": "Compliance",
            "deadline": "2026-11-01",
            "status": "Not started",
        }],
    },
}


def test_workspace_roundtrip_and_recalculation() -> None:
    response = client.post("/workspace/validate", json=WORKSPACE)
    assert response.status_code == 200, response.text
    restored = response.json()
    assert restored == WORKSPACE
    report = client.post("/audits/report", json=restored["audit"]).json()
    assert report["fail_count"] == 1
    assert report["compliance_rate"] == 0
    assert restored["cap"]["target"] == 95


@pytest.mark.parametrize("change", [
    {"format": "unsupported"},
    {"cap": {**WORKSPACE["cap"], "target": 101}},
    {"cap": {**WORKSPACE["cap"], "target": -1}},
    {"cap": {**WORKSPACE["cap"], "actions": []}},
    {"cap": {**WORKSPACE["cap"], "actions": [{
        **WORKSPACE["cap"]["actions"][0], "status": "Invented",
    }]}},
    {"cap": {**WORKSPACE["cap"], "actions": [{
        **WORKSPACE["cap"]["actions"][0], "deadline": "2026-10-01",
    }]}},
    {"cap": {**WORKSPACE["cap"], "actions": [{
        **WORKSPACE["cap"]["actions"][0], "owner": "   ",
    }]}},
    {"compliance_rate": 100},
])
def test_invalid_workspaces_are_rejected(change: dict) -> None:
    payload = deepcopy(WORKSPACE)
    payload.update(change)
    assert client.post("/workspace/validate", json=payload).status_code == 422


def test_import_rejects_diagnosis_not_in_source_note() -> None:
    payload = deepcopy(WORKSPACE)
    payload["audit"]["encounters"][0]["note"] = "Diagnosis: I96"
    response = client.post("/workspace/validate", json=payload)
    assert response.status_code == 422
    assert "diagnosis found in this note" in response.json()["detail"]
