from unittest.mock import patch


def test_rejects_missing_internal_key(client):
    response = client.post(
        "/api/v1/agents/execute",
        json={"task": "Plan a launch"}
    )

    assert response.status_code == 401


def test_rejects_empty_task(client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={"task": " "}
    )

    assert response.status_code == 400


def test_rejects_invalid_language(client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Plan a launch",
            "language": "fr"
        }
    )

    assert response.status_code == 400


@patch(
    "app.agents.manager.AIGateway.chat",
    return_value="A practical launch plan."
)
def test_executes_general_agent(mock_chat, client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Plan a small online store launch",
            "language": "en"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "completed"
    assert data["agent"] == "general_assistant"
    assert data["result"] == "A practical launch plan."
    assert "task_id" in data
    assert len(data["task_id"]) == 36
    assert "created_at" in data

    mock_chat.assert_called_once()
