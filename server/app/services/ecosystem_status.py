"""Cached, sanitized proxy client for swarm-board's GET /api/public/status."""

from __future__ import annotations

import time
from dataclasses import dataclass

import httpx
from pydantic import ValidationError

from app.schemas.ecosystem import EcosystemStatusCounts, EcosystemStatusResponse
from app.settings import Settings


@dataclass(slots=True)
class _CacheEntry:
    url: str
    expires_at: float
    payload: EcosystemStatusResponse


_cache: _CacheEntry | None = None


def _offline_response() -> EcosystemStatusResponse:
    return EcosystemStatusResponse(
        available=False,
        at=None,
        service_count=0,
        counts=EcosystemStatusCounts(),
        services=[],
    )


def reset_ecosystem_status_cache() -> None:
    """Clear the in-memory TTL cache (used by tests)."""
    global _cache
    _cache = None


async def fetch_ecosystem_status_raw(
    url: str,
    timeout_seconds: float,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> EcosystemStatusResponse:
    """Fetch and strictly sanitize swarm-board's public status payload."""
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
        "at": raw.get("at"),
        "service_count": raw.get("serviceCount", raw.get("service_count", 0)),
        "counts": raw.get("counts") if isinstance(raw.get("counts"), dict) else {},
        "services": raw.get("services")
        if isinstance(raw.get("services"), list)
        else [],
    }
    return EcosystemStatusResponse.model_validate(normalized)


async def get_ecosystem_status(
    settings: Settings,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> EcosystemStatusResponse:
    """Return cached live ecosystem status, degrading cleanly when offline."""
    global _cache

    url = settings.SWARM_BOARD_STATUS_URL.strip()
    if not url:
        return _offline_response()

    now = time.monotonic()
    ttl = max(1, int(settings.SWARM_BOARD_STATUS_TTL_SECONDS))
    if _cache is not None and _cache.url == url and now < _cache.expires_at:
        return _cache.payload

    try:
        payload = await fetch_ecosystem_status_raw(
            url,
            settings.SWARM_BOARD_STATUS_TIMEOUT_SECONDS,
            transport=transport,
        )
        cache_ttl = ttl
    except httpx.HTTPError, ValueError, ValidationError:
        payload = _offline_response()
        cache_ttl = min(ttl, 5)

    _cache = _CacheEntry(url=url, expires_at=now + cache_ttl, payload=payload)
    return payload
