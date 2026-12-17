import pytest
from httpx import AsyncClient
from pytest_mock import MockFixture


@pytest.mark.asyncio
async def test_health_ready(client: AsyncClient) -> None:
    response = await client.get(
        "/health/ready",
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_health_live(client: AsyncClient) -> None:
    response = await client.get(
        "/health/live",
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_health_live_fails_on_leaked_connections(client: AsyncClient, mocker: MockFixture) -> None:
    mocker.patch("amt.api.routes.health.leaked_connections", return_value=2)

    response = await client.get("/health/live")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "leaked_connections": 2}
