"""Tests for runtime public demo-tool visibility gating."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.main import app
from app.schemas.ecosystem import PortfolioToolItem, PortfolioToolsResponse
from app.services.portfolio_tools import reset_portfolio_tools_cache
from app.settings import get_settings


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    reset_portfolio_tools_cache()


def _showcase_payload(
    *enabled_slugs: str, auth_slugs: set[str] | None = None
) -> PortfolioToolsResponse:
    auth_set = auth_slugs or set()
    return PortfolioToolsResponse(
        available=True,
        surface="showcase",
        tools=[
            PortfolioToolItem(
                slug=slug,
                name=slug.replace("-", " ").title(),
                category="utility",
                enabled=True,
                requires_auth=slug in auth_set,
            )
            for slug in enabled_slugs
        ],
    )


@pytest.mark.asyncio
async def test_resume_surface_blocks_public_tool_endpoints(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(update={"PUBLIC_SURFACE": "resume"})
    app.dependency_overrides[get_settings] = lambda: override
    try:
        calc = await client.post(
            "/api/tools/calculator",
            json={"a": 2, "b": 3, "op": "+"},
        )
        pw = await client.post("/api/tools/password-generator", json={"length": 16})
        qr = await client.post(
            "/api/tools/qr-generator",
            json={"content": "https://example.com", "error_level": "M"},
        )
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert calc.status_code == 404
    assert pw.status_code == 404
    assert qr.status_code == 404


@pytest.mark.asyncio
async def test_managed_surface_fails_closed_when_offline_or_resume(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={"PUBLIC_SURFACE": "managed", "SWARM_BOARD_TOOLS_URL": ""}
    )
    app.dependency_overrides[get_settings] = lambda: override
    try:
        resp = await client.post(
            "/api/tools/calculator",
            json={"a": 2, "b": 3, "op": "+"},
        )
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_managed_surface_allows_only_enabled_slugs(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(return_value=_showcase_payload("calculator"))
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch):
            allowed = await client.post(
                "/api/tools/calculator",
                json={"a": 6, "b": 7, "op": "*"},
            )
            blocked = await client.post(
                "/api/tools/password-generator",
                json={"length": 16},
            )
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert allowed.status_code == 200
    assert allowed.json()["result"] == 42
    assert blocked.status_code == 404


@pytest.mark.asyncio
async def test_managed_surface_enforces_requires_auth_when_flagged(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(
        return_value=_showcase_payload("calculator", auth_slugs={"calculator"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch):
            resp = await client.post(
                "/api/tools/calculator",
                json={"a": 1, "b": 2, "op": "+"},
            )
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_managed_surface_sitemap_only_lists_enabled_surfaces(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(return_value=_showcase_payload("calculator"))
    try:
        with patch("app.routers.seo.get_portfolio_tools", mock_fetch):
            resp = await client.get("/sitemap.xml")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 200
    assert "/tools</loc>" in resp.text
    assert "/news</loc>" not in resp.text
    assert "/profile</loc>" not in resp.text
