from collections.abc import Iterator

import pytest
from astra_arena.config import Settings
from astra_arena.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    root = tmp_path_factory.mktemp("astra")
    settings = Settings(
        environment="test",
        database_url=f"sqlite+aiosqlite:///{root / 'test.db'}",
        token_secret="test-secret-with-at-least-thirty-two-characters",
        model_directory=root / "models",
        auto_seed=True,
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def admin_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@astra-arena.local", "password": "AstraArena!2026"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="session")
def analyst_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@astra-arena.local", "password": "AstraArena!2026"},
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
