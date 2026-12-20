"""Auth cookie flag helpers."""

from fastapi import Response

from app.core.cookies import auth_cookie_flags, clear_auth_cookies
from app.settings import Settings


def test_cookie_secure_in_production() -> None:
    settings = Settings.model_construct(
        APP_ENV="production",
        BASE_URL="http://localhost",
    )
    assert auth_cookie_flags(settings)["secure"] is True


def test_cookie_secure_in_staging_even_on_http() -> None:
    settings = Settings.model_construct(
        APP_ENV="staging",
        BASE_URL="http://staging.example.com",
    )
    assert auth_cookie_flags(settings)["secure"] is True


def test_cookie_secure_on_https_base_url_in_development() -> None:
    settings = Settings.model_construct(
        APP_ENV="development",
        BASE_URL="https://preview.example.com",
    )
    assert auth_cookie_flags(settings)["secure"] is True


def test_cookie_not_secure_on_local_http_dev() -> None:
    settings = Settings.model_construct(
        APP_ENV="development",
        BASE_URL="http://localhost:3000",
    )
    assert auth_cookie_flags(settings)["secure"] is False


def test_clear_auth_cookies_mirrors_security_flags() -> None:
    settings = Settings.model_construct(
        APP_ENV="production",
        BASE_URL="https://example.com",
    )
    response = Response()
    clear_auth_cookies(response, settings)

    set_cookies = response.headers.getlist("set-cookie")
    assert len(set_cookies) == 2
    for header in set_cookies:
        lowered = header.lower()
        assert "httponly" in lowered
        assert "secure" in lowered
        assert "samesite=lax" in lowered
        assert "path=/" in lowered
