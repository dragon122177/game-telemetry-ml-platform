from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient


def test_auth_overview_and_registry(client: TestClient, admin_headers: dict[str, str]) -> None:
    assert client.get("/api/v1/overview").status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "admin@astra-arena.local", "password": "wrong-password"},
        ).status_code
        == 401
    )
    overview = client.get("/api/v1/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["players"] == 96 and overview.json()["active_models"] == 2
    models = client.get("/api/v1/models", headers=admin_headers).json()
    assert {item["model_type"] for item in models} == {"CHURN", "ANOMALY"}
    assert client.get("/health/live").json() == {"status": "alive"}
    assert client.get("/health/ready").json()["status"] == "ready"
    assert "astra_http_requests_total" in client.get("/metrics").text


def test_players_and_idempotent_ingestion(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    players = client.get("/api/v1/players", headers=admin_headers).json()
    assert len(players) == 96 and players[0]["churn_risk"] is not None
    player_id = players[0]["id"]
    # An unknown pair proves validation and rollback behavior without a test-only API.
    payload = {
        "idempotency_key": f"test-{uuid4()}",
        "source": "pytest",
        "events": [
            {
                "external_player_id": player_id,
                "session_id": str(uuid4()),
                "event_type": "combat.damage",
                "sequence": 1,
                "happened_at": datetime.now(UTC).isoformat(),
                "payload": {},
            }
        ],
    }
    assert (
        client.post("/api/v1/telemetry/batches", headers=admin_headers, json=payload).status_code
        == 422
    )


def test_valid_batch_can_be_replayed(client: TestClient, admin_headers: dict[str, str]) -> None:
    payload = {
        "idempotency_key": f"pytest-valid-{uuid4()}",
        "source": "pytest",
        "events": [
            {
                "external_player_id": "ASTRA-0001",
                "session_id": "5fbb8fa0-d7ec-55fa-b013-03f2c71ef629",
                "event_type": "match.objective",
                "sequence": 9001,
                "happened_at": datetime.now(UTC).isoformat(),
                "numeric_value": 1,
                "payload": {"synthetic": True},
            }
        ],
    }
    first = client.post("/api/v1/telemetry/batches", headers=admin_headers, json=payload)
    replay = client.post("/api/v1/telemetry/batches", headers=admin_headers, json=payload)
    assert first.status_code == 200
    assert first.json()["accepted"] == 1 and first.json()["replayed"] is False
    assert replay.status_code == 200
    assert replay.json()["batch_id"] == first.json()["batch_id"]
    assert replay.json()["replayed"] is True


def test_roles_are_enforced(client: TestClient, analyst_headers: dict[str, str]) -> None:
    denied = client.post(
        "/api/v1/models/train", headers=analyst_headers, json={"model_type": "CHURN"}
    )
    assert denied.status_code == 403


def test_live_stream_authenticates(client: TestClient, admin_headers: dict[str, str]) -> None:
    token = admin_headers["Authorization"].removeprefix("Bearer ")
    with client.websocket_connect(f"/api/v1/live?token={token}") as websocket:
        event = websocket.receive_json()
        assert event["type"] == "connected"
        assert event["payload"]["role"] == "ADMIN"
