"""Sentry initialization guards and error capture behavior."""

from pathlib import Path
from unittest.mock import patch

import pytest
from _pytest.monkeypatch import MonkeyPatch

from app.core.logging import logger
from app.settings import get_settings
from tests.env_helpers import ENV_SCENARIOS_DIR, activate_env_file, scenario_env

_DSN = "https://fake@example.invalid/0"


def test_sentry_disabled_without_dsn() -> None:
    """Empty DSN keeps Sentry off regardless of other flags."""
    settings = get_settings()
    assert settings.sentry_enabled() is False


@pytest.mark.parametrize(
    ("app_env", "sentry_enabled_flag", "expected", "base_name"),
    [
        ("development", "false", False, None),
        ("development", "true", True, None),
        ("test", "false", False, None),
        ("test", "true", True, None),
        ("production", "false", True, "production-csrf.env"),
        ("staging", "false", True, None),
    ],
)
def test_sentry_enabled_matrix(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
    app_env: str,
    sentry_enabled_flag: str,
    expected: bool,
    base_name: str | None,
) -> None:
    """Local/test are opt-in; staging/production turn on when a DSN is set."""
    overrides: dict[str, str] = {
        "APP_ENV": app_env,
        "SERVER_SENTRY_DSN": _DSN,
        "SENTRY_ENABLED": sentry_enabled_flag,
        "UNTRUSTED_URL_TOOLS_ENABLED": "false",
    }
    base = ENV_SCENARIOS_DIR / base_name if base_name else None
    env_kwargs = {"base": base, **overrides} if base is not None else overrides
    activate_env_file(monkeypatch, scenario_env(tmp_path, **env_kwargs))
    try:
        assert get_settings().sentry_enabled() is expected
    finally:
        get_settings.cache_clear()


def test_logger_capture_exception_on_error() -> None:
    """Logger.error with an exception forwards to Sentry capture."""
    error = ValueError("boom")
    with patch("sentry_sdk.capture_exception") as capture:
        logger.error("Task failed", error=error)
    capture.assert_called_once_with(error)


@pytest.mark.asyncio
async def test_fastapi_handlers_capture_exception_once() -> None:
    """Non-operational ApiError and unhandled exceptions capture once via logger."""
    from httpx import ASGITransport, AsyncClient

    from app.core.exceptions import ApiError
    from app.main import create_app

    test_app = create_app()

    @test_app.get("/_test/api-error")
    async def _api_error() -> None:
        raise ApiError(500, "boom", is_operational=False)

    @test_app.get("/_test/unhandled")
    async def _unhandled() -> None:
        raise RuntimeError("crash")

    transport = ASGITransport(app=test_app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with patch("sentry_sdk.capture_exception") as capture:
            resp = await client.get("/_test/api-error")
        assert resp.status_code == 500
        assert capture.call_count == 1

        with patch("sentry_sdk.capture_exception") as capture:
            resp = await client.get("/_test/unhandled")
        assert resp.status_code == 500
        assert capture.call_count == 1


def test_todobot_sentry_init_guarded_by_setting(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    """todobot initializes Sentry only when settings.sentry_enabled() is true."""
    from app.todobot.main import _init_todobot_sentry

    activate_env_file(
        monkeypatch,
        scenario_env(
            tmp_path,
            APP_ENV="development",
            SERVER_SENTRY_DSN=_DSN,
            SENTRY_ENABLED="false",
        ),
    )
    try:
        with patch("app.todobot.main.sentry_sdk.init") as init_mock:
            _init_todobot_sentry()
        init_mock.assert_not_called()
    finally:
        get_settings.cache_clear()

    activate_env_file(
        monkeypatch,
        scenario_env(
            tmp_path,
            APP_ENV="staging",
            SERVER_SENTRY_DSN=_DSN,
            SERVER_SENTRY_RELEASE="abc123",
            UNTRUSTED_URL_TOOLS_ENABLED="false",
        ),
    )
    try:
        with patch("app.todobot.main.sentry_sdk.init") as init_mock:
            _init_todobot_sentry()
        init_mock.assert_called_once_with(
            dsn=_DSN,
            environment="staging",
            release="abc123",
            data_collection={
                "user_info": False,
                "cookies": {"mode": "off"},
                "http_bodies": [],
            },
        )
        from sentry_sdk.client import get_options

        resolved = get_options(**init_mock.call_args.kwargs)
        assert resolved["data_collection"]["user_info"] is False
        assert resolved["data_collection"]["cookies"] == {"mode": "off"}
        assert resolved["data_collection"]["http_bodies"] == []
    finally:
        get_settings.cache_clear()


def test_api_sentry_init_options_valid_for_sdk(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    """FastAPI _init_sentry passes only options accepted by the installed sentry-sdk."""
    from sentry_sdk.client import get_options

    from app.main import _init_sentry

    activate_env_file(
        monkeypatch,
        scenario_env(
            tmp_path,
            APP_ENV="staging",
            SERVER_SENTRY_DSN=_DSN,
            SERVER_SENTRY_RELEASE="portfolio-glorng-test",
            UNTRUSTED_URL_TOOLS_ENABLED="false",
        ),
    )
    try:
        with patch("app.main.sentry_sdk.init") as init_mock:
            _init_sentry()
        init_mock.assert_called_once()
        resolved = get_options(**init_mock.call_args.kwargs)
        assert resolved["dsn"] == _DSN
        assert resolved["environment"] == "staging"
        assert resolved["release"] == "portfolio-glorng-test"
        assert resolved["data_collection"]["user_info"] is False
        assert resolved["data_collection"]["cookies"] == {"mode": "off"}
        assert resolved["data_collection"]["http_bodies"] == []
    finally:
        get_settings.cache_clear()
