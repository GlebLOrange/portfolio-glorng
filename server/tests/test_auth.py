from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import jwt
import pytest
from httpx import AsyncClient

from app.core.deps import get_job_queue_dep
from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_reset_token,
    create_verification_token,
    decode_token,
    require_matching_session_version,
)
from app.db.registry import DatabaseRegistry
from app.main import app
from app.services.user import create_user, get_user_by_email
from app.settings import get_settings
from app.workers.job_names import JobName
from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, STRONG_PASSWORD

# --- Registration ---


@pytest.mark.asyncio
async def test_register_disabled(
    client: AsyncClient, registry: DatabaseRegistry
) -> None:
    resp = await client.post(
        "/api/auth/register",
        json={
            "email": "new.user@glorng.dev",
            "password": STRONG_PASSWORD,
            "password_confirm": STRONG_PASSWORD,
            "accept_terms": True,
        },
    )
    assert resp.status_code == 403
    assert "disabled" in resp.json()["detail"].lower()
    assert await get_user_by_email(registry, "new.user@glorng.dev") is None


# --- Login ---


@pytest.mark.asyncio
async def test_login_unverified(
    client: AsyncClient, registry: DatabaseRegistry
) -> None:
    await create_user(
        registry,
        email="unverified@glorng.dev",
        password=STRONG_PASSWORD,
        permissions=[],
        is_verified=False,
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": "unverified@glorng.dev", "password": STRONG_PASSWORD},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Invalid email or password"


@pytest.mark.asyncio
async def test_login_verified(client: AsyncClient, admin_user: object) -> None:
    resp = await client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    assert resp.status_code == 200
    assert resp.json()["message"] == "Login successful"
    assert resp.cookies.get("access_token")
    assert resp.cookies.get("refresh_token")


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, admin_user: object) -> None:
    resp = await client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": "WrongPass123!"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/auth/login",
        json={"email": "nobody@glorng.dev", "password": STRONG_PASSWORD},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_rejects_non_owner(
    client: AsyncClient, registry: DatabaseRegistry
) -> None:
    """Verified non-admin accounts cannot sign in during admin-only tests."""
    email = "demo.reader@random.oi"
    await create_user(
        registry,
        email=email,
        password=STRONG_PASSWORD,
        permissions=[],
        is_verified=True,
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": email, "password": STRONG_PASSWORD},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Invalid email or password"


# --- Me ---


@pytest.mark.asyncio
async def test_me_unauthorized(client: AsyncClient) -> None:
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_authenticated(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/auth/me")
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == ADMIN_EMAIL
    assert "platform:superuser" in data["permissions"]
    assert data["is_verified"] is True
    assert "timezone" in data
    assert "preferences" in data


# --- Token Refresh ---


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, login_tokens: dict[str, str]) -> None:
    resp = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": login_tokens["refresh_token"]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_refresh_invalid_token(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": "garbage.token.value"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_reuse_prevented(
    client: AsyncClient, login_tokens: dict[str, str]
) -> None:
    """After refreshing, the old refresh token should be blacklisted."""
    await client.post(
        "/api/auth/refresh",
        json={"refresh_token": login_tokens["refresh_token"]},
    )
    resp = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": login_tokens["refresh_token"]},
    )
    assert resp.status_code == 401


# --- Logout ---


@pytest.mark.asyncio
async def test_logout(
    client: AsyncClient,
    login_tokens: dict[str, str],
) -> None:
    access = login_tokens["access_token"]
    resp = await client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {access}"},
        json={"refresh_token": login_tokens["refresh_token"]},
    )
    assert resp.status_code == 200
    assert "Logged out" in resp.json()["message"]


@pytest.mark.asyncio
async def test_access_after_logout(
    client: AsyncClient,
    login_tokens: dict[str, str],
) -> None:
    """Access token should be blacklisted after logout."""
    access = login_tokens["access_token"]
    await client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {access}"},
    )
    resp = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {access}"},
    )
    assert resp.status_code == 401


# --- Email Verification ---


@pytest.mark.asyncio
async def test_verify_email(client: AsyncClient, registry: DatabaseRegistry) -> None:
    email = "verify-me@glorng.dev"
    await create_user(
        registry,
        email=email,
        password=STRONG_PASSWORD,
        permissions=[],
        is_verified=False,
    )
    token = create_verification_token(email)
    resp = await client.post("/api/auth/verify", json={"token": token})
    assert resp.status_code == 200
    assert "verified" in resp.json()["message"].lower()


@pytest.mark.asyncio
async def test_verify_invalid_token(client: AsyncClient) -> None:
    resp = await client.post("/api/auth/verify", json={"token": "invalidtoken"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_verify_reuse_prevented(
    client: AsyncClient, registry: DatabaseRegistry
) -> None:
    """Verification token should be single-use."""
    email = "verify-once@glorng.dev"
    await create_user(
        registry,
        email=email,
        password=STRONG_PASSWORD,
        permissions=[],
        is_verified=False,
    )
    token = create_verification_token(email)
    await client.post("/api/auth/verify", json={"token": token})
    resp = await client.post("/api/auth/verify", json={"token": token})
    assert resp.status_code == 401


# --- Forgot / Reset Password ---


@pytest.mark.asyncio
async def test_forgot_password_enqueues_reset_email(
    client: AsyncClient,
    admin_user: object,
) -> None:
    mock_queue = AsyncMock()
    mock_queue.enqueue = AsyncMock(return_value="job-reset")
    app.dependency_overrides[get_job_queue_dep] = lambda: mock_queue
    try:
        resp = await client.post(
            "/api/auth/forgot-password",
            json={"email": ADMIN_EMAIL},
        )
        assert resp.status_code == 200
        mock_queue.enqueue.assert_awaited_once()
        assert mock_queue.enqueue.await_args.args[0] == JobName.SEND_RESET_EMAIL
        assert mock_queue.enqueue.await_args.args[1] == ADMIN_EMAIL
    finally:
        app.dependency_overrides.pop(get_job_queue_dep, None)


@pytest.mark.asyncio
async def test_forgot_password_existing(
    client: AsyncClient, admin_user: object
) -> None:
    resp = await client.post(
        "/api/auth/forgot-password",
        json={"email": ADMIN_EMAIL},
    )
    assert resp.status_code == 200
    assert "reset link" in resp.json()["message"].lower()


@pytest.mark.asyncio
async def test_forgot_password_nonexistent(client: AsyncClient) -> None:
    """Should return 200 even for unknown emails to prevent enumeration."""
    resp = await client.post(
        "/api/auth/forgot-password",
        json={"email": "nobody@example.com"},
    )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_forgot_password_ignores_non_owner_user(
    client: AsyncClient,
    registry: DatabaseRegistry,
) -> None:
    """Single-owner auth never queues password reset emails for non-owner accounts."""
    await create_user(
        registry,
        email="other@glorng.dev",
        password=STRONG_PASSWORD,
        permissions=[],
        is_verified=True,
    )
    mock_queue = AsyncMock()
    mock_queue.enqueue = AsyncMock(return_value="job-reset")
    app.dependency_overrides[get_job_queue_dep] = lambda: mock_queue
    try:
        resp = await client.post(
            "/api/auth/forgot-password",
            json={"email": "other@glorng.dev"},
        )
        assert resp.status_code == 200
        mock_queue.enqueue.assert_not_awaited()
    finally:
        app.dependency_overrides.pop(get_job_queue_dep, None)


@pytest.mark.asyncio
async def test_reset_password_invalid_token(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/auth/reset-password",
        json={
            "token": "badtoken",
            "new_password": STRONG_PASSWORD,
            "password_confirm": STRONG_PASSWORD,
        },
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_reset_password_success(
    client: AsyncClient,
    admin_user: object,
) -> None:
    new_password = "ResetTestPass456!"
    token = create_reset_token(ADMIN_EMAIL)
    resp = await client.post(
        "/api/auth/reset-password",
        json={
            "token": token,
            "new_password": new_password,
            "password_confirm": new_password,
        },
    )
    assert resp.status_code == 200
    assert "success" in resp.json()["message"].lower()

    login = await client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": new_password},
    )
    assert login.status_code == 200
    assert login.cookies.get("access_token")


@pytest.mark.asyncio
async def test_reset_password_revokes_prior_sessions(
    client: AsyncClient,
    db,
) -> None:
    from tests.factories import create_user

    user = await create_user(
        db,
        email="reset-revoke@glorng.dev",
        password=STRONG_PASSWORD,
        permissions=[],
    )
    # Mint tokens directly: login is admin-only, but reset still bumps session_version.
    old_access = create_access_token(
        str(user.public_id),
        user_id=user.id,
        session_version=user.session_version,
    )
    old_refresh = create_refresh_token(
        str(user.public_id),
        session_version=user.session_version,
    )

    new_password = "ResetTestPass456!"
    reset = await client.post(
        "/api/auth/reset-password",
        json={
            "token": create_reset_token(user.email),
            "new_password": new_password,
            "password_confirm": new_password,
        },
    )
    assert reset.status_code == 200

    me = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {old_access}"},
    )
    assert me.status_code == 401

    refresh = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert refresh.status_code == 401


def test_access_token_includes_session_version() -> None:
    token = create_access_token("subject", user_id=1, session_version=3)
    payload = decode_token(token)
    assert payload["sv"] == 3
    assert payload["uid"] == 1


def test_require_matching_session_version_fail_closed() -> None:
    with pytest.raises(ValueError, match="missing session version"):
        require_matching_session_version({"type": "access"}, 0)

    require_matching_session_version({"sv": 2}, 2)

    with pytest.raises(ValueError, match="revoked"):
        require_matching_session_version({"sv": 1}, 2)


def test_legacy_access_token_without_sv_is_rejected_by_matcher() -> None:
    """Tokens minted before session_version must not validate (D1 fail closed)."""
    settings = get_settings()
    legacy = jwt.encode(
        {
            "sub": "subject",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
            "iat": datetime.now(UTC),
            "type": "access",
            "jti": "legacy-jti",
        },
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    payload = decode_token(legacy)
    with pytest.raises(ValueError, match="missing session version"):
        require_matching_session_version(payload, 0)


def test_password_policy_rejects_over_72_utf8_bytes() -> None:
    """Passwords exceeding bcrypt's 72-byte UTF-8 input limit raise ValueError."""
    from app.core.password_policy import validate_password_strength

    ok = "Aa1!" + "x" * 68
    assert len(ok.encode("utf-8")) == 72
    assert validate_password_strength(ok) == ok

    with pytest.raises(ValueError, match="72 bytes"):
        validate_password_strength("Aa1!" + "x" * 69)

    # 30 chars, 120 UTF-8 bytes (4 bytes per emoji).
    multibyte = "Aa1!" + "😀" * 20
    assert len(multibyte) < 72
    assert len(multibyte.encode("utf-8")) > 72
    with pytest.raises(ValueError, match="72 bytes"):
        validate_password_strength(multibyte)
