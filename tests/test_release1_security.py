def test_session_cookie_security_defaults_are_set(app):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["MAX_CONTENT_LENGTH"] == 32 * 1024


def test_workflow_rejects_non_string_agent_ids(client):
    response = client.post(
        "/api/v1/workflows/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Run a safe test workflow",
            "language": "en",
            "agent_ids": [{"invalid": "agent"}]
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_agent_ids"


def test_workflow_rejects_empty_agent_ids(client):
    response = client.post(
        "/api/v1/workflows/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Run a safe test workflow",
            "language": "en",
            "agent_ids": []
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_agent_ids"
