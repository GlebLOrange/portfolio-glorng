"""Cached, sanitized proxy client for swarm-board's GET /api/public/portfolio-tools."""

from __future__ import annotations

import time
from dataclasses import dataclass

import httpx
from pydantic import ValidationError

from app.schemas.ecosystem import PortfolioToolsResponse
from app.settings import Settings


@dataclass(slots=True)
class _CacheEntry:
    url: str
    expires_at: float
    payload: PortfolioToolsResponse


_cache: _CacheEntry | None = None


def _offline_response() -> PortfolioToolsResponse:
    return PortfolioToolsResponse(
        available=False,
        surface="resume",
        tools=[],
    )


def reset_portfolio_tools_cache() -> None:
    """Clear the in-memory TTL cache (used by tests)."""
    global _cache
    _cache = None


def _normalize_tools(raw_tools: object) -> list[dict[str, object]]:
    if not isinstance(raw_tools, list):
        raise ValueError("tools must be a list")
    normalized: list[dict[str, object]] = []
    for item in raw_tools:
        if not isinstance(item, dict):
            raise ValueError("tool entry must be an object")
        normalized.append(
            {
                "slug": item.get("slug"),
                "name": item.get("name"),
                "category": item.get("category"),
                "enabled": item.get("enabled", False),
                "requires_auth": item.get(
                    "requiresAuth", item.get("requires_auth", False)
                ),
            }
        )
    return normalized


async def fetch_portfolio_tools_raw(
    url: str,
    timeout_seconds: float,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> PortfolioToolsResponse:
    """Fetch and strictly sanitize swarm-board's public portfolio-tools payload."""
    async with httpx.AsyncClient(
        timeout=timeout_seconds, transport=transport
    ) as client:
        response = await client.get(url)
        response.raise_for_status()
        raw = response.json()
    if not isinstance(raw, dict):
        return _offline_response()
    normalized: dict[str, object] = {
        "available": True,
        "surface": raw.get("surface"),
        "tools": _normalize_tools(raw.get("tools", [])),
    }
    return PortfolioToolsResponse.model_validate(normalized)


async def get_portfolio_tools(
    settings: Settings,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> PortfolioToolsResponse:
    """Return cached demo-tool visibility, failing closed to resume-only when offline."""
    global _cache

    url = settings.SWARM_BOARD_TOOLS_URL.strip()
    if not url:
        return _offline_response()

    now = time.monotonic()
    ttl = max(1, int(settings.SWARM_BOARD_TOOLS_TTL_SECONDS))
    if _cache is not None and _cache.url == url and now < _cache.expires_at:
        return _cache.payload

    try:
        payload = await fetch_portfolio_tools_raw(
            url,
            settings.SWARM_BOARD_TOOLS_TIMEOUT_SECONDS,
            transport=transport,
        )
        cache_ttl = ttl
    except httpx.HTTPError, ValueError, ValidationError:
        payload = _offline_response()
        cache_ttl = min(ttl, 5)

    _cache = _CacheEntry(url=url, expires_at=now + cache_ttl, payload=payload)
    return payload
