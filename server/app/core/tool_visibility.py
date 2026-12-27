"""Runtime visibility guard for public CV demo tools.

Enforces `PUBLIC_SURFACE` modes:
- Unset / other (local dev): all mounted tool endpoints remain open.
- ``resume``: public demo tool endpoints return 404.
- ``managed``: delegates to cached ``swarm-board`` ``GET /api/public/portfolio-tools``
  and fails closed (404) when offline, ``surface != "showcase"``, or the slug is
  disabled. When ``requires_auth`` is true for an enabled slug, an authenticated
  session is required.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import Request

from app.core.deps import AppSettings, _resolve_user_from_token
from app.core.exceptions import NotFoundError, UnauthorizedError
from app.db.deps import get_registry
from app.services.portfolio_tools import get_portfolio_tools


def _extract_raw_token(request: Request) -> str | None:
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    return request.cookies.get("access_token")


def require_public_tool_enabled(
    slug: str,
) -> Callable[[Request, AppSettings], Awaitable[None]]:
    """FastAPI dependency enforcing surface-level visibility for a demo tool slug."""

    async def _enforce_tool_visibility(
        request: Request,
        settings: AppSettings,
    ) -> None:
        if settings.is_resume_surface():
            raise NotFoundError("Not found")

        if not settings.is_managed_surface():
            return

        payload = await get_portfolio_tools(settings)
        if not payload.available or payload.surface != "showcase":
            raise NotFoundError("Not found")

        matched = next(
            (tool for tool in payload.tools if tool.slug == slug and tool.enabled),
            None,
        )
        if matched is None:
            raise NotFoundError("Not found")

        if matched.requires_auth:
            raw_token = _extract_raw_token(request)
            if not raw_token:
                raise UnauthorizedError("Not authenticated")
            user = await _resolve_user_from_token(
                get_registry(request),
                raw_token,
                strict=True,
                request=request,
            )
            if user is None:
                raise UnauthorizedError("Not authenticated")

    return _enforce_tool_visibility
