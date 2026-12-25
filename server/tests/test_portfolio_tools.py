"""Tests for the sanitized swarm-board portfolio-tools visibility proxy."""

from __future__ import annotations

import httpx
import pytest

from app.main import app
from app.services.portfolio_tools import (
    get_portfolio_tools,
    reset_portfolio_tools_cache,
)
from app.settings import get_settings


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    reset_portfolio_tools_cache()


@pytest.mark.asyncio
async def test_unconfigured_url_returns_resume_fallback(
    client: httpx.AsyncClient,
) -> None:
    base = get_settings()
    override = base.model_copy(update={"SWARM_BOARD_TOOLS_URL": ""})
    app.dependency_overrides[get_settings] = lambda: override
    try:
        resp = await client.get("/api/status/portfolio-tools")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 200
    body = resp.json()
    assert body == {"available": False, "surface": "resume", "tools": []}


@pytest.mark.asyncio
async def test_sanitizes_extra_fields_and_caches_within_ttl() -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            200,
            json={
                "schemaVersion": 1,
                "surface": "showcase",
                "hostname": "secret-host.local",
                "configPath": "/home/deploy/config/catalog/portfolio-tools.yaml",
                "tools": [
                    {
                        "slug": "calculator",
                        "name": "Calculator",
                        "category": "utility",
                        "enabled": True,
                        "requiresAuth": False,
                        "notes": "internal operator note",
                        "extraSecret": "nope",
                    },
                    {
                        "slug": "qr-generator",
                        "name": "QR Generator",
                        "category": "utility",
                        "enabled": False,
                        "requires_auth": True,
                    },
                ],
            },
        )

    transport = httpx.MockTransport(handler)
    settings = get_settings().model_copy(
        update={
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
            "SWARM_BOARD_TOOLS_TTL_SECONDS": 30,
            "SWARM_BOARD_TOOLS_TIMEOUT_SECONDS": 2.0,
        }
    )

    first = await get_portfolio_tools(settings, transport=transport)
    second = await get_portfolio_tools(settings, transport=transport)

    assert calls == 1
    assert first.available is True
    assert first.surface == "showcase"
    assert len(first.tools) == 2
    assert first.tools[0].slug == "calculator"
    assert first.tools[0].enabled is True
    assert first.tools[0].requires_auth is False
    assert first.tools[1].requires_auth is True
    assert first == second

    dumped = first.model_dump()
    assert "hostname" not in dumped
    assert "configPath" not in dumped
    assert "notes" not in dumped["tools"][0]
    assert "extraSecret" not in dumped["tools"][0]


@pytest.mark.asyncio
async def test_upstream_errors_and_invalid_payloads_fail_closed_to_resume() -> None:
    def handler_500(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    def handler_bad_json(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-json")

    def handler_timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    def handler_invalid_surface(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"surface": "admin", "tools": []})

    def handler_invalid_slug(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "surface": "showcase",
                "tools": [
                    {
                        "slug": "../etc/passwd",
                        "name": "Bad",
                        "category": "utility",
                        "enabled": True,
                        "requiresAuth": False,
                    }
                ],
            },
        )

    base = get_settings().model_copy(
        update={
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
            "SWARM_BOARD_TOOLS_TTL_SECONDS": 30,
            "SWARM_BOARD_TOOLS_TIMEOUT_SECONDS": 0.5,
        }
    )

    for handler in (
        handler_500,
        handler_bad_json,
        handler_timeout,
        handler_invalid_surface,
        handler_invalid_slug,
    ):
        reset_portfolio_tools_cache()
        result = await get_portfolio_tools(base, transport=httpx.MockTransport(handler))
        assert result.available is False
        assert result.surface == "resume"
        assert result.tools == []
