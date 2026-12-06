from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_page_renders_nova_inspection_interface():
    response = client.get("/")
    assert response.status_code == 200
    assert "NOVA <span>Research Lab</span>" in response.text
    assert "Run a sample experiment" in response.text
    assert "Research a question" in response.text
    assert "/api/research" in response.text


def test_health_endpoint_reports_service_status():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["version"] == "0.2.0"


def test_experiment_api_runs_and_returns_all_stages():
    response = client.post("/api/experiments", json={
        "question": "Does 12 plus 3 equal 15?",
        "left": 12,
        "right": 3,
        "operation": "add",
        "expected": 15,
    })
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "completed"
    assert len(body["stages_completed"]) == 9
    assert body["observation"] == 15
    assert body["comparison"]["matched_prediction"] is True
    assert body["model_update"]["observed_result"] == 15


def test_mismatched_prediction_is_reported_honestly():
    response = client.post("/api/experiments", json={
        "question": "Does 12 plus 3 equal 20?",
        "left": 12,
        "right": 3,
        "operation": "add",
        "expected": 20,
    })
    assert response.status_code == 200
    assert response.json()["comparison"]["matched_prediction"] is False


def test_division_by_zero_is_rejected():
    response = client.post("/api/experiments", json={
        "question": "Can we divide by zero?",
        "left": 10,
        "right": 0,
        "operation": "divide",
        "expected": 0,
    })
    assert response.status_code == 422
    assert "Division by zero" in response.json()["detail"]


def test_invalid_operation_is_rejected_by_request_validation():
    response = client.post("/api/experiments", json={
        "question": "Invalid operation test",
        "left": 1,
        "right": 2,
        "operation": "execute-code",
        "expected": 3,
    })
    assert response.status_code == 422


def test_capabilities_endpoint_lists_verified_capabilities():
    response = client.get("/api/capabilities")
    assert response.status_code == 200
    capabilities = {item["capability"]: item for item in response.json()["capabilities"]}
    assert capabilities["arithmetic"]["supported"] is True
    assert capabilities["external_ai_reasoning"]["supported"] is False
    assert capabilities["persistent_storage"]["supported"] is False


def test_capability_assessment_accepts_arithmetic_alias():
    response = client.post("/api/capabilities/assess", json={"requested": "addition"})
    assert response.status_code == 200
    assert response.json()["capability"] == "arithmetic"
    assert response.json()["should_attempt"] is True


def test_capability_assessment_accepts_source_based_web_research():
    response = client.post("/api/capabilities/assess", json={"requested": "web research"})
    assert response.status_code == 200
    assert response.json()["supported"] is True
    assert response.json()["should_attempt"] is True


def test_unknown_capability_fails_closed():
    response = client.post("/api/capabilities/assess", json={"requested": "telepathy"})
    assert response.status_code == 200
    assert response.json()["decision"] == "not_supported"
    assert response.json()["should_attempt"] is False


def test_web_research_format_variants_resolve_to_same_capability():
    variants = [
        "web research",
        "web-research",
        "web_research",
        "web   research",
    ]

    for requested in variants:
        response = client.post(
            "/api/capabilities/assess",
            json={"requested": requested},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["capability"] == "web_research"
        assert body["supported"] is True
        assert body["should_attempt"] is True


def test_whitespace_only_capability_request_is_rejected():
    response = client.post(
        "/api/capabilities/assess",
        json={"requested": "   "},
    )

    assert response.status_code == 422


def test_whitespace_only_experiment_question_is_rejected():
    response = client.post(
        "/api/experiments",
        json={
            "question": "   ",
            "left": 12,
            "right": 3,
            "operation": "add",
            "expected": 15,
        },
    )

    assert response.status_code == 422


def test_research_endpoint_returns_source_attributed_report(monkeypatch):
    from app import main

    expected = {
        "status": "completed",
        "question": "languages in Benue",
        "summary": "Review the evidence.",
        "sources": [{"source": "Wikipedia", "title": "Benue State", "url": "https://en.wikipedia.org/wiki/Benue_State"}],
        "source_errors": [],
        "limitations": [],
        "retrieved_at": "2026-12-06T00:00:00+00:00",
    }
    monkeypatch.setattr(main, "research_question", lambda question, max_results: expected)

    response = client.post("/api/research", json={"question": "languages in Benue"})

    assert response.status_code == 200
    assert response.json() == expected


def test_research_endpoint_rejects_blank_question():
    response = client.post("/api/research", json={"question": "   "})
    assert response.status_code == 422


def test_research_endpoint_enforces_result_limit():
    response = client.post("/api/research", json={"question": "Benue", "max_results": 6})
    assert response.status_code == 422
