from unittest.mock import patch

from sqlalchemy.exc import OperationalError


def test_health_endpoint_checks_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "nova-ai"
    assert data["database"] == "connected"


def test_health_returns_degraded_when_database_is_unavailable(client, app):
    engine = app.extensions["nova_db_engine"]
    with patch.object(engine, "connect", side_effect=OperationalError(
        "SELECT 1", {}, Exception("database unavailable")
    )):
        response = client.get("/api/health")

    assert response.status_code == 503
    data = response.get_json()
    assert data["status"] == "degraded"
    assert data["database"] == "unavailable"
    assert "database unavailable" not in response.get_data(as_text=True)
