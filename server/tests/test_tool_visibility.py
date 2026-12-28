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
    assert "/reviews</loc>" not in resp.text
    assert "/profile</loc>" not in resp.text


@pytest.mark.asyncio
async def test_managed_surface_allows_public_reviews_and_blocks_guest_send_email(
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
        return_value=_showcase_payload(
            "reviews",
            "send-email",
            auth_slugs={"send-email"},
        )
    )
    try:
        with (
            patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch),
            patch("app.routers.seo.get_portfolio_tools", mock_fetch),
        ):
            public_reviews = await client.get("/api/feedback/public")
            guest_email = await client.get("/api/tools/email/envelope")
            sitemap = await client.get("/sitemap.xml")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert public_reviews.status_code == 200
    assert guest_email.status_code == 401
    assert "/reviews</loc>" in sitemap.text


@pytest.mark.asyncio
async def test_managed_surface_allows_authenticated_admin_send_email(
    auth_client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(
        return_value=_showcase_payload(
            "reviews",
            "send-email",
            auth_slugs={"send-email"},
        )
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch):
            admin_email = await auth_client.get("/api/tools/email/envelope")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert admin_email.status_code == 200


@pytest.mark.asyncio
async def test_managed_surface_restricts_auth_to_single_owner_login_logout_password(
    client: httpx.AsyncClient,
    registry,
    admin_user: object,
) -> None:
    from app.core.security import create_access_token
    from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, STRONG_PASSWORD
    from tests.factories import create_user

    other = await create_user(
        registry,
        email="other-user@glorng.dev",
        password=STRONG_PASSWORD,
        permissions=[],
    )
    other_token = create_access_token(
        str(other.public_id),
        user_id=other.id,
        session_version=other.session_version,
    )

    override = get_settings().model_copy(update={"PUBLIC_SURFACE": "managed"})
    app.dependency_overrides[get_settings] = lambda: override
    try:
        with patch("app.core.deps.get_settings", return_value=override):
            other_me = await client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {other_token}"},
            )
            forgot = await client.post(
                "/api/auth/forgot-password",
                json={"email": ADMIN_EMAIL},
            )
            prefs = await client.get("/api/auth/me/preferences")
            login = await client.post(
                "/api/auth/login",
                json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
            )
            owner_me = await client.get("/api/auth/me")
            logout = await client.post("/api/auth/logout")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert other_me.status_code == 403
    assert forgot.status_code == 404
    assert prefs.status_code == 404
    assert login.status_code == 200
    assert owner_me.status_code == 200
    assert owner_me.json()["email"] == ADMIN_EMAIL
    assert logout.status_code == 200


@pytest.mark.asyncio
async def test_resume_surface_blocks_auth_endpoints(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(update={"PUBLIC_SURFACE": "resume"})
    app.dependency_overrides[get_settings] = lambda: override
    try:
        login = await client.post(
            "/api/auth/login",
            json={"email": "admin@admin.admin", "password": "Password123!"},
        )
        me = await client.get("/api/auth/me")
        logout = await client.post("/api/auth/logout")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert login.status_code == 404
    assert me.status_code == 404
    assert logout.status_code == 404


@pytest.mark.asyncio
async def test_managed_surface_blocks_expenses_when_disabled_or_unauthenticated(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "EXPENSES_ENABLED": False,
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    disabled_fetch = AsyncMock(return_value=_showcase_payload("calculator"))
    enabled_fetch = AsyncMock(
        return_value=_showcase_payload("expenses", auth_slugs={"expenses"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", disabled_fetch):
            off_ledger = await client.get("/api/tools/expenses/catalog")
            off_rates = await client.get("/api/tools/expense-calculator/rates")
        with patch("app.core.tool_visibility.get_portfolio_tools", enabled_fetch):
            guest_ledger = await client.get("/api/tools/expenses/catalog")
            guest_rates = await client.get("/api/tools/expense-calculator/rates")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert off_ledger.status_code == 404
    assert off_rates.status_code == 404
    assert guest_ledger.status_code == 401
    assert guest_rates.status_code == 401


@pytest.mark.asyncio
async def test_managed_surface_allows_authenticated_owner_expenses(
    auth_client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "EXPENSES_ENABLED": False,
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(
        return_value=_showcase_payload("expenses", auth_slugs={"expenses"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch):
            catalog = await auth_client.get("/api/tools/expenses/catalog")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert catalog.status_code == 200
    assert "currencies" in catalog.json()


@pytest.mark.asyncio
async def test_managed_surface_blocks_data_extract_when_disabled_or_unauthenticated(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    disabled_fetch = AsyncMock(return_value=_showcase_payload("calculator"))
    enabled_fetch = AsyncMock(
        return_value=_showcase_payload("data-extract", auth_slugs={"data-extract"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", disabled_fetch):
            off_resp = await client.get("/api/tools/data-extract/batches")
        with patch("app.core.tool_visibility.get_portfolio_tools", enabled_fetch):
            guest_resp = await client.get("/api/tools/data-extract/batches")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert off_resp.status_code == 404
    assert guest_resp.status_code == 401


@pytest.mark.asyncio
async def test_managed_surface_allows_authenticated_owner_data_extract(
    auth_client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(
        return_value=_showcase_payload("data-extract", auth_slugs={"data-extract"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch):
            resp = await auth_client.get("/api/tools/data-extract/batches")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 200
    assert "items" in resp.json()


@pytest.mark.asyncio
async def test_managed_surface_blocks_file_share_when_disabled_or_unauthenticated(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    disabled_fetch = AsyncMock(return_value=_showcase_payload("calculator"))
    enabled_fetch = AsyncMock(
        return_value=_showcase_payload("file-share", auth_slugs={"file-share"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", disabled_fetch):
            off_list = await client.get("/api/tools/file-share")
            off_dl = await client.get("/f/abc123")
        with patch("app.core.tool_visibility.get_portfolio_tools", enabled_fetch):
            guest_list = await client.get("/api/tools/file-share")
            guest_dl = await client.get("/f/abc123")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert off_list.status_code == 404
    assert off_dl.status_code == 404
    assert guest_list.status_code == 401
    assert guest_dl.status_code == 401


@pytest.mark.asyncio
async def test_managed_surface_allows_authenticated_owner_file_share(
    auth_client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(
        return_value=_showcase_payload("file-share", auth_slugs={"file-share"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch):
            resp = await auth_client.get("/api/tools/file-share")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 200
    assert "items" in resp.json()


@pytest.mark.asyncio
async def test_managed_surface_blocks_health_checker_when_disabled_or_unauthenticated(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    disabled_fetch = AsyncMock(return_value=_showcase_payload("calculator"))
    enabled_fetch = AsyncMock(
        return_value=_showcase_payload("health-checker", auth_slugs={"health-checker"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", disabled_fetch):
            off_resp = await client.get("/api/tools/health-checker")
        with patch("app.core.tool_visibility.get_portfolio_tools", enabled_fetch):
            guest_resp = await client.get("/api/tools/health-checker")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert off_resp.status_code == 404
    assert guest_resp.status_code == 401


@pytest.mark.asyncio
async def test_managed_surface_allows_authenticated_owner_health_checker(
    auth_client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(
        return_value=_showcase_payload("health-checker", auth_slugs={"health-checker"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch):
            resp = await auth_client.get("/api/tools/health-checker")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 200
    assert "items" in resp.json()


@pytest.mark.asyncio
async def test_managed_surface_blocks_ai_chat_when_disabled_or_unauthenticated(
    client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    disabled_fetch = AsyncMock(return_value=_showcase_payload("calculator"))
    enabled_fetch = AsyncMock(
        return_value=_showcase_payload("ai-chat", auth_slugs={"ai-chat"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", disabled_fetch):
            off_resp = await client.get("/api/tools/ai-chat/config")
        with patch("app.core.tool_visibility.get_portfolio_tools", enabled_fetch):
            guest_resp = await client.get("/api/tools/ai-chat/config")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert off_resp.status_code == 404
    assert guest_resp.status_code == 401


@pytest.mark.asyncio
async def test_managed_surface_allows_authenticated_owner_ai_chat_config(
    auth_client: httpx.AsyncClient,
) -> None:
    override = get_settings().model_copy(
        update={
            "PUBLIC_SURFACE": "managed",
            "AI_CHAT_ENABLED": True,
            "GROQ_API_KEY": "gsk_test_key",
            "SWARM_BOARD_TOOLS_URL": "http://127.0.0.1:8787/api/public/portfolio-tools",
        }
    )
    app.dependency_overrides[get_settings] = lambda: override
    mock_fetch = AsyncMock(
        return_value=_showcase_payload("ai-chat", auth_slugs={"ai-chat"})
    )
    try:
        with patch("app.core.tool_visibility.get_portfolio_tools", mock_fetch):
            resp = await auth_client.get("/api/tools/ai-chat/config")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert resp.status_code == 200
    body = resp.json()
    assert body["enabled"] is True
    assert body["configured"] is True
