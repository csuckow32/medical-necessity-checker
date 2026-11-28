from fastapi.testclient import TestClient
import pytest

from app.main import app

client = TestClient(app)


def test_health_and_frontend() -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/status").json() == {"status": "ok"}
    assert "ComplyLoop Audit Tool" in client.get("/").text


def test_chart_review_labels_keep_existing_route() -> None:
    html = client.get("/provider-note-review").text
    navigation = client.get("/static/js/navigation.js").text
    assert 'href="/provider-note-review" data-app-link>Chart Review</a>' in html
    assert '"/provider-note-review": ["Chart Review"' in navigation
    assert '"/": ["ComplyLoop Audit Tool"' in navigation
    assert client.get("/openapi.json").json()["info"]["title"] == "ComplyLoop Audit Tool"


def test_legacy_checker_url_redirects_to_provider_note_review() -> None:
    response = client.get("/checker", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/provider-note-review"
    assert client.get("/checker").status_code == 200


def test_legacy_dashboard_url_redirects_to_home() -> None:
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/"
    assert client.get("/dashboard").status_code == 200


@pytest.mark.parametrize("path", [
    "/", "/provider-note-review", "/audit", "/cap",
])
def test_frontend_page_routes_support_direct_navigation(path: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'aria-label="Main navigation"' in response.text
    assert f'href="{path}" data-app-link' in response.text
    assert "/static/js/navigation.js" in response.text


@pytest.mark.parametrize("path", ["/education", "/template"])
def test_removed_pages_are_not_available(path: str) -> None:
    assert client.get(path).status_code == 404
    assert f'href="{path}"' not in client.get("/").text


@pytest.mark.parametrize("path,content_type", [
    ("/static/css/style.css", "text/css"),
    ("/static/js/navigation.js", "javascript"),
    ("/static/js/app.js", "javascript"),
    ("/static/js/notes.js", "javascript"),
    ("/static/js/audit.js", "javascript"),
    ("/static/js/improvement.js", "javascript"),
])
def test_shared_frontend_assets_are_served(path: str, content_type: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert content_type in response.headers["content-type"]
    assert response.text.strip()


def test_rule_listing_and_lookup() -> None:
    rules = client.get("/rules").json()
    assert len(rules) == 1
    assert rules[0]["cpt_code"] == "DEMO-001"
    rule = client.get("/rules/demo-001").json()
    assert client.get("/lcd/demo-001").json() == rule
    assert rule["policy_id"] == "PRACTICE-DEMO-001"
    assert len(rule["required_elements"]) == 3
    assert client.get("/rules/DEMO-999").status_code == 404
    assert client.get("/lcd/DEMO-999").status_code == 404


def test_complete_covered_request_passes() -> None:
    response = client.post(
        "/check",
        json={
            "cpt": " demo-001 ",
            "icd10": "dx-demo-01",
            "documentation": ["demo-indication", "DEMO-PLAN", "DEMO-SUPERVISION"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["coverage_status"] == "COVERED"
    assert data["overall_result"] == "PASS"
    assert data["missing_elements"] == []


def test_covered_request_with_missing_checklist_items_is_conditional() -> None:
    response = client.post(
        "/check",
        json={"cpt": "DEMO-001", "icd10": "DX-DEMO-02", "documentation": []},
    )
    data = response.json()
    assert data["overall_result"] == "CONDITIONAL_PASS"
    assert data["risk_level"] == "HIGH"
    assert len(data["missing_elements"]) == 3


def test_partial_checklist_has_moderate_risk() -> None:
    response = client.post(
        "/check",
        json={
            "cpt": "DEMO-001",
            "icd10": "DX-DEMO-02",
            "documentation": ["DEMO-INDICATION"],
        },
    )
    data = response.json()
    assert data["overall_result"] == "CONDITIONAL_PASS"
    assert data["risk_level"] == "MODERATE"
    assert len(data["missing_elements"]) == 2


def test_explicit_non_covered_diagnosis_fails() -> None:
    response = client.post(
        "/check",
        json={"cpt": "DEMO-001", "icd10": "DX-DEMO-99", "documentation": []},
    )
    data = response.json()
    assert data["coverage_status"] == "NOT_COVERED"
    assert data["overall_result"] == "FAIL"


def test_unknown_diagnosis_requires_review_not_fail() -> None:
    response = client.post(
        "/check",
        json={"cpt": "DEMO-001", "icd10": "DX-UNKNOWN", "documentation": []},
    )
    data = response.json()
    assert data["coverage_status"] == "UNKNOWN"
    assert data["overall_result"] == "REVIEW_REQUIRED"


def test_unsupported_procedure_requires_review() -> None:
    response = client.post(
        "/check",
        json={"cpt": "DEMO-999", "icd10": "DX-DEMO-01", "documentation": []},
    )
    data = response.json()
    assert data["coverage_status"] == "UNKNOWN"
    assert data["overall_result"] == "REVIEW_REQUIRED"
    assert data["policy"] is None


def test_unexpected_request_fields_are_rejected() -> None:
    response = client.post(
        "/check",
        json={"cpt": "DEMO-001", "icd10": "DX-DEMO-01", "documentation": [], "phi": "not accepted"},
    )
    assert response.status_code == 422
