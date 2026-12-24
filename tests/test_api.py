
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


def test_rejects_unknown_agent(client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Research renewable energy",
            "agent_id": "unknown_agent"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_agent"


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


@patch(
    "app.agents.manager.AIGateway.chat",
    return_value="Research report on renewable energy."
)
def test_executes_research_agent(mock_chat, client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Research renewable energy",
            "language": "en",
            "agent_id": "research_agent"
        }
    )

    assert response.status_code == 200

    data = response.get_json()
    assert data["status"] == "completed"
    assert data["agent"] == "research_agent"
    assert data["result"] == (
        "Research report on renewable energy."
    )
    assert "task_id" in data

    mock_chat.assert_called_once()


@patch(
    "app.agents.manager.AIGateway.chat",
    return_value="A practical business plan for a solar energy startup."
)
def test_executes_business_agent(mock_chat, client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Create a business plan for a small solar energy startup in India.",
            "language": "en",
            "agent_id": "business_agent"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "completed"
    assert data["agent"] == "business_agent"
    assert data["result"] == (
        "A practical business plan for a solar energy startup."
    )
    assert "task_id" in data

    mock_chat.assert_called_once()


@patch(
    "app.agents.manager.AIGateway.chat",
    return_value="Python code generated successfully."
)
def test_executes_developer_agent(mock_chat, client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Write a Python function to calculate factorial.",
            "language": "en",
            "agent_id": "developer_agent"
        }
    )

    assert response.status_code == 200
    data = response.get_json()

    assert data["status"] == "completed"
    assert data["agent"] == "developer_agent"
    assert data["result"] == (
        "Python code generated successfully."
    )
    assert "task_id" in data

    mock_chat.assert_called_once()


@patch(
    "app.agents.manager.AIGateway.chat",
    return_value="A complete digital marketing strategy."
)
def test_executes_marketing_agent(mock_chat, client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Create a digital marketing strategy for a small online business.",
            "language": "en",
            "agent_id": "marketing_agent"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "completed"
    assert data["agent"] == "marketing_agent"
    assert data["result"] == (
        "A complete digital marketing strategy."
    )
    assert "task_id" in data

    mock_chat.assert_called_once()


@patch(
    "app.agents.manager.AIGateway.chat",
    return_value="A clear financial analysis with budget and cash-flow recommendations."
)
def test_executes_finance_agent(mock_chat, client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Analyze a small business budget and explain its cash flow.",
            "language": "en",
            "agent_id": "finance_agent"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "completed"
    assert data["agent"] == "finance_agent"
    assert data["result"] == (
        "A clear financial analysis with budget and cash-flow recommendations."
    )
    assert "task_id" in data

    mock_chat.assert_called_once()


@patch(
    "app.agents.manager.AIGateway.chat",
    return_value="A coordinated project plan with clear agent handoffs."
)
def test_executes_manager_agent(mock_chat, client):
    response = client.post(
        "/api/v1/agents/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "task": "Plan a launch for a small online business.",
            "language": "en",
            "agent_id": "manager_agent"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "completed"
    assert data["agent"] == "manager_agent"
    assert data["result"] == (
        "A coordinated project plan with clear agent handoffs."
    )
    assert "task_id" in data

    mock_chat.assert_called_once()
    
