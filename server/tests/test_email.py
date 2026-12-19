import pytest
from httpx import AsyncClient

from app.core.email import (
    ConsoleBackend,
    SMTP_TIMEOUT_SECONDS,
    render_verification_email,
    render_verification_email_plain,
)
from app.schemas.email import EmailSend, render_email_plain
from app.settings import get_settings
from tests.conftest import ADMIN_EMAIL


@pytest.mark.asyncio
async def test_email_preview_escapes_html(auth_client: AsyncClient) -> None:
    settings = get_settings()
    resp = await auth_client.post(
        "/api/tools/email/preview",
        json={
            "to": "user@example.com",
            "subject": "Test",
            "body": "<script>alert(1)</script>",
        },
    )
    assert resp.status_code == 200
    payload = resp.json()
    html = payload["html"]
    assert "<script>" not in html
    assert "alert(1)" in html
    assert f"{settings.BASE_URL.rstrip('/')}/brand/gy-logo-512.png" in html
    assert payload["from_address"] == settings.SMTP_FROM
    assert payload["reply_to"] == ADMIN_EMAIL
    assert payload["to"] == "user@example.com"


@pytest.mark.asyncio
async def test_email_envelope(auth_client: AsyncClient) -> None:
    settings = get_settings()
    resp = await auth_client.get("/api/tools/email/envelope")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["from_address"] == settings.SMTP_FROM
    assert payload["reply_to"] == ADMIN_EMAIL


@pytest.mark.asyncio
async def test_email_preview_unauthorized(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/tools/email/preview",
        json={"to": "user@example.com", "subject": "Hi", "body": "Hello"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_email_subject_rejects_crlf(auth_client: AsyncClient) -> None:
    resp = await auth_client.post(
        "/api/tools/email/preview",
        json={
            "to": "user@example.com",
            "subject": "Hi\r\nBcc: evil@example.com",
            "body": "Hello",
        },
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_console_backend_logs_metadata_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    logged: list[dict[str, object]] = []

    def capture_info(
        _message: str, *, context: dict[str, object] | None = None
    ) -> None:
        logged.append(context or {})

    monkeypatch.setattr("app.core.email.logger.info", capture_info)

    token = "super-secret-token"
    html = render_verification_email(token, "https://example.com")
    plain = render_verification_email_plain(token, "https://example.com")
    await ConsoleBackend().send("user@example.com", "Verify your email", html, plain)

    assert len(logged) == 1
    context = logged[0]
    assert context["to"] == "user@example.com"
    assert context["subject"] == "Verify your email"
    assert "html_bytes" in context
    assert "plain_bytes" in context
    assert "body_preview" not in context
    assert "plain_preview" not in context
    assert token not in str(context)


@pytest.mark.asyncio
async def test_email_body_max_length(auth_client: AsyncClient) -> None:
    resp = await auth_client.post(
        "/api/tools/email/preview",
        json={
            "to": "user@example.com",
            "subject": "Hi",
            "body": "x" * 5001,
        },
    )
    assert resp.status_code == 422


def test_smtp_timeout_is_ten_seconds() -> None:
    assert SMTP_TIMEOUT_SECONDS == 10


def test_render_email_plain_uses_shared_helper() -> None:
    data = EmailSend(to="user@example.com", subject="Hello", body="Line one\nLine two")
    plain = render_email_plain(data)
    assert plain.startswith("Hello\n\n")
    assert "Line one" in plain
    assert "Line two" in plain
    assert plain.endswith("— Gleb.Y\n")
