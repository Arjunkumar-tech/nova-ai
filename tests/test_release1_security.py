def test_session_cookie_security_defaults_are_set(app):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_workflow_rejects_non_string_agent_ids(client):
    response = client.post(
        "/api/v1/workflows/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Create a plan",
            "language": "en",
            "agent_ids": ["research_agent", {"unexpected": "object"}]
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_agent_ids"


def test_workflow_rejects_duplicate_agent_ids(client):
    response = client.post(
        "/api/v1/workflows/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Create a plan",
            "language": "en",
            "agent_ids": ["research_agent", "research_agent"]
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_workflow"
