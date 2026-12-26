def test_tool_api_rejects_missing_key(client):
    response = client.post(
        "/api/v1/tools/execute",
        json={
            "tool": "calculator",
            "arguments": {"expression": "2+2"}
        }
    )

    assert response.status_code == 401


def test_tool_api_calculator(client):
    response = client.post(
        "/api/v1/tools/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "tool": "calculator",
            "arguments": {"expression": "(12+8)*3"}
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "completed"
    assert data["tool"] == "calculator"
    assert data["result"] == 60
    assert "usage" in data


def test_tool_api_text_stats(client):
    response = client.post(
        "/api/v1/tools/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "tool": "text_stats",
            "arguments": {"text": "NOVA AI"}
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["result"] == {
        "characters": 7,
        "words": 2,
        "lines": 1
    }


def test_tool_api_json_validation(client):
    response = client.post(
        "/api/v1/tools/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "tool": "validate_json",
            "arguments": {"json_text": '{"ready":true}'}
        }
    )

    assert response.status_code == 200
    assert response.get_json()["result"] == {
        "valid": True,
        "type": "object"
    }


def test_tool_api_rejects_unknown_tool(client):
    response = client.post(
        "/api/v1/tools/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "tool": "shell",
            "arguments": {"command": "whoami"}
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == (
        "tool_execution_rejected"
    )


def test_tool_api_rejects_extra_arguments(client):
    response = client.post(
        "/api/v1/tools/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "tool": "calculator",
            "arguments": {
                "expression": "1+1",
                "unsafe": True
            }
        }
    )

    assert response.status_code == 400


def test_tool_api_rejects_extra_request_fields(client):
    response = client.post(
        "/api/v1/tools/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "tool": "calculator",
            "arguments": {"expression": "1+1"},
            "command": "unsafe"
        }
    )

    assert response.status_code == 400


def test_tool_api_rejects_invalid_arguments(client):
    response = client.post(
        "/api/v1/tools/execute",
        headers={"X-NOVA-API-KEY": "test-internal-key"},
        json={
            "tool": "calculator",
            "arguments": ["1+1"]
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_arguments"
    
