"""Feature flag helpers."""

from pathlib import Path

import pytest
from httpx import AsyncClient

from app.core.feature_flags import (
    is_ai_search_enabled,
    is_service_enabled,
)
from app.settings import get_settings
from tests.env_helpers import activate_env_file, scenario_env


def test_ai_search_requires_flag_and_api_key(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    activate_env_file(
        monkeypatch,
        scenario_env(tmp_path, AI_SEARCH_ENABLED="true", GROQ_API_KEY=""),
    )
    assert is_ai_search_enabled() is False
    get_settings.cache_clear()


def test_ai_search_enabled_with_key(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    activate_env_file(
        monkeypatch,
        scenario_env(tmp_path, AI_SEARCH_ENABLED="true", GROQ_API_KEY="sk-test-key"),
    )
    assert is_ai_search_enabled() is True
    get_settings.cache_clear()


def test_service_enabled_returns_true_for_registered_services() -> None:
    assert is_service_enabled("news") is True
    assert is_service_enabled("calculator") is True


@pytest.mark.asyncio
async def test_removed_tools_omitted_from_catalog(client: AsyncClient) -> None:
    catalog = await client.get("/api/platform/catalog")
    assert catalog.status_code == 200
    slugs = {item["slug"] for item in catalog.json()["services"]}
    for removed in (
        "email",
        "expenses",
        "recipes",
        "file-share",
        "ai-chat",
        "data-extract",
        "health-checker",
    ):
        assert removed not in slugs


@pytest.mark.asyncio
async def test_sitemap_omits_retired_expense_calculator(
    client: AsyncClient,
) -> None:
    resp = await client.get("/sitemap.xml")
    assert resp.status_code == 200
    assert "/expense-calculator" not in resp.text
