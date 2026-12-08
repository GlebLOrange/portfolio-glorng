"""CSRF helpers for cookie-authenticated API requests."""

from starlette.requests import Request

from app.core.cookies import ACCESS_COOKIE, REFRESH_COOKIE
from app.settings import get_settings

_MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
_EXEMPT_PREFIXES = (
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/forgot-password",
    "/api/auth/reset-password",
    "/api/auth/verify",
    "/api/feedback",
    "/api/auth/github",
)


def _origin_allowed(request: Request, allowed_origins: list[str]) -> bool:
    normalized = [allowed.rstrip("/") for allowed in allowed_origins]
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") in normalized:
        return True
    referer = request.headers.get("referer", "")
    for allowed in normalized:
        if referer == allowed or referer.startswith(f"{allowed}/"):
            return True
    return False


def csrf_origin_rejected(request: Request) -> bool:
    """Return True when a cookie-auth mutating request fails origin checks."""
    settings = get_settings()
    # Skip only for local/unit environments; staging and production enforce CSRF.
    if settings.APP_ENV in {"development", "test"}:
        return False
    if request.method not in _MUTATING_METHODS:
        return False
    path = request.url.path
    if not path.startswith("/api"):
        return False
    if path.startswith("/api/auth/refresh"):
        if REFRESH_COOKIE not in request.cookies:
            return False
        return not _origin_allowed(request, settings.CORS_ORIGINS)
    if any(path.startswith(prefix) for prefix in _EXEMPT_PREFIXES):
        return False
    if ACCESS_COOKIE not in request.cookies:
        return False
    return not _origin_allowed(request, settings.CORS_ORIGINS)
