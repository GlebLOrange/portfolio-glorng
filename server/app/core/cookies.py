"""Shared auth cookie constants and flag helpers."""

from typing import Literal, TypedDict

from fastapi import Response

from app.settings import Settings, is_deployed_env

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"


class CookieFlags(TypedDict):
    httponly: bool
    secure: bool
    samesite: Literal["lax", "strict", "none"]
    path: str


def auth_cookie_flags(settings: Settings) -> CookieFlags:
    """Return cookie attributes aligned with environment and BASE_URL scheme."""
    base = settings.BASE_URL.strip().lower()
    secure = is_deployed_env(settings.APP_ENV) or base.startswith("https://")
    return {
        "httponly": True,
        "secure": secure,
        "samesite": "lax",
        "path": "/",
    }


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
    settings: Settings,
) -> None:
    """Set HttpOnly access and refresh cookies on the response."""
    flags = auth_cookie_flags(settings)
    response.set_cookie(
        ACCESS_COOKIE,
        access_token,
        max_age=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        **flags,
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        **flags,
    )


def clear_auth_cookies(response: Response, settings: Settings) -> None:
    """Clear auth cookies using matching secure, httponly, and samesite flags."""
    flags = auth_cookie_flags(settings)
    response.delete_cookie(ACCESS_COOKIE, **flags)
    response.delete_cookie(REFRESH_COOKIE, **flags)
