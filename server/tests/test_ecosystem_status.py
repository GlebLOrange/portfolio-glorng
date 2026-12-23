"""Tests for the sanitized swarm-board ecosystem status proxy."""

from __future__ import annotations

import httpx
import pytest

from app.main import app
from app.services.ecosystem_status import (
    get_ecosystem_status,
    reset_ecosystem_status_cache,
)
from app.settings import get_settings


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    reset_ecosystem_status_cache()


@pytest.mark.asyncio
async def test_unconfigured_url_returns_offline(client: httpx.AsyncClient) -> None:
    base = get_settings()
    override = base.model_copy(update={"SWARM_BOARD_STATUS_URL": ""})
    app.dependency_overrides[get_settings] = lambda: override
    try:
        resp = await client.get("/api/status/ecosystem")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 200
    body = resp.json()
    assert body["available"] is False
    assert body["service_count"] == 0
    assert body["services"] == []


@pytest.mark.asyncio
async def test_sanitizes_extra_fields_and_caches_within_ttl() -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            200,
            json={
                "ok": True,
                "at": "2026-12-21T12:00:00Z",
                "serviceCount": 2,
                "hostname": "secret-host.local",
                "counts": {"up": 2, "down": 0, "unknown": 0, "syncing": 0, "error": 0},
                "services": [
                    {
                        "id": "portfolio-glorng",
                        "name": "Portfolio",
                        "desired": "running",
                        "probe": "up",
                        "sync": "synced",
                        "ip": "10.0.0.5",
                        "containerName": "secret-container",
                    },
                    {
                        "id": "video-cdn",
                        "name": "Video CDN",
                        "desired": "running",
                        "probe": "up",
                        "sync": "synced",
                    },
                ],
            },
        )

    transport = httpx.MockTransport(handler)
    settings = get_settings().model_copy(
        update={
            "SWARM_BOARD_STATUS_URL": "http://127.0.0.1:8787/api/public/status",
            "SWARM_BOARD_STATUS_TTL_SECONDS": 30,
            "SWARM_BOARD_STATUS_TIMEOUT_SECONDS": 2.0,
        }
    )

    first = await get_ecosystem_status(settings, transport=transport)
    second = await get_ecosystem_status(settings, transport=transport)

    assert calls == 1
    assert first.available is True
    assert first.service_count == 2
    assert first.counts.up == 2
    assert len(first.services) == 2
    assert first == second

    dumped = first.model_dump()
    assert "hostname" not in dumped
    assert "ip" not in dumped["services"][0]
    assert "containerName" not in dumped["services"][0]


@pytest.mark.asyncio
async def test_upstream_errors_degrade_gracefully() -> None:
    def handler_500(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    def handler_bad_json(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-json")

    def handler_timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    base = get_settings().model_copy(
        update={
            "SWARM_BOARD_STATUS_URL": "http://127.0.0.1:8787/api/public/status",
            "SWARM_BOARD_STATUS_TTL_SECONDS": 15,
            "SWARM_BOARD_STATUS_TIMEOUT_SECONDS": 0.5,
        }
    )

    for handler in (handler_500, handler_bad_json, handler_timeout):
        reset_ecosystem_status_cache()
        result = await get_ecosystem_status(
            base, transport=httpx.MockTransport(handler)
        )
        assert result.available is False
        assert result.service_count == 0
        assert result.services == []
