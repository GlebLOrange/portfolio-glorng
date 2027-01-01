"""Unit tests for non-blocking swarm-board push telemetry (logs + audit)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.core import app_log_persist, telemetry_ingest
from app.core.request_context import request_id_var
from app.core.telemetry_ingest import (
    MAX_INGEST_BATCH_ITEMS,
    drain_audit_queue,
    drain_pending_audit_tasks,
    enqueue_audit_event,
    push_audit_events,
    push_logs,
)
from app.db.documents.audit import (
    AuditActorType,
    AuditCategory,
    AuditEvent,
    AuditSource,
)
from app.db.registry import DatabaseRegistry
from app.services.audit import AuditRecord, AuditService
from app.settings import Settings, get_settings
from tests.env_helpers import activate_env_file, scenario_env


def _configured_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "SWARM_BOARD_INGEST_URL": "http://swarm-board:8787/",
        "SWARM_BOARD_INGEST_TOKEN": "ingest-secret-token",
        "SWARM_BOARD_INGEST_SERVICE_ID": "portfolio-glorng",
        "SWARM_BOARD_INGEST_TIMEOUT_SECONDS": 2.0,
    }
    values.update(overrides)
    return get_settings().model_copy(update=values)


def _sample_log_entry(**overrides: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "timestamp": "2026-12-29T06:00:00+00:00",
        "level": "warning",
        "logger": "app.routers.tools",
        "message": "Upstream rate limit hit",
        "request_id": "req-abc-123",
        "path": "/api/tools/weather",
        "status_code": 429,
    }
    entry.update(overrides)
    return entry


def _sample_audit_event(**overrides: Any) -> AuditEvent:
    kwargs: dict[str, Any] = {
        "id": 42,
        "occurred_at": datetime(2026, 12, 29, 6, 5, 0, tzinfo=UTC),
        "category": AuditCategory.DOMAIN.value,
        "action": "task.created",
        "actor_type": AuditActorType.USER.value,
        "actor_id": 7,
        "source": AuditSource.WEB_ADMIN.value,
        "resource_type": "task",
        "resource_id": 99,
        "metadata_": {"title": "Ship telemetry"},
        "request_id": "req-audit-999",
    }
    kwargs.update(overrides)
    return AuditEvent(**kwargs)


def test_ingest_settings_default_to_disabled() -> None:
    settings = get_settings()
    assert settings.SWARM_BOARD_INGEST_URL == ""
    assert settings.SWARM_BOARD_INGEST_TOKEN == ""
    assert settings.SWARM_BOARD_INGEST_SERVICE_ID == "portfolio-glorng"
    assert settings.swarm_board_ingest_enabled() is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("url", "token"),
    [
        ("", ""),
        ("http://swarm-board:8787", ""),
        ("", "only-token"),
    ],
)
async def test_push_is_noop_when_unconfigured(url: str, token: str) -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"ok": True})

    settings = _configured_settings(
        SWARM_BOARD_INGEST_URL=url,
        SWARM_BOARD_INGEST_TOKEN=token,
    )
    transport = httpx.MockTransport(handler)

    assert (
        await push_logs([_sample_log_entry()], settings=settings, transport=transport)
        is False
    )
    assert (
        await push_audit_events(
            [_sample_audit_event()],
            settings=settings,
            transport=transport,
        )
        is False
    )
    assert (
        enqueue_audit_event(
            _sample_audit_event(), settings=settings, transport=transport
        )
        is False
    )
    assert calls == 0


@pytest.mark.asyncio
async def test_push_logs_payload_auth_and_request_id() -> None:
    captured: list[tuple[str, str, dict[str, str], dict[str, Any]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(
            (
                request.method,
                str(request.url),
                dict(request.headers),
                json.loads(request.content.decode("utf-8")),
            ),
        )
        return httpx.Response(
            200,
            json={
                "ok": True,
                "serviceId": "portfolio-glorng",
                "kind": "app_logs",
                "accepted": 2,
                "duplicates": 0,
            },
        )

    settings = _configured_settings()
    entries = [
        _sample_log_entry(),
        _sample_log_entry(
            level="error",
            message="Unhandled error",
            request_id="req-err-456",
            error="boom",
            error_type="RuntimeError",
        ),
    ]

    ok = await push_logs(
        entries, settings=settings, transport=httpx.MockTransport(handler)
    )

    assert ok is True
    assert len(captured) == 1
    method, url, headers, body = captured[0]
    assert method == "POST"
    assert url == "http://swarm-board:8787/api/ingest/logs"
    assert headers["authorization"] == "Bearer ingest-secret-token"
    assert body["serviceId"] == "portfolio-glorng"
    assert len(body["items"]) == 2
    assert body["items"][0] == {
        "timestamp": "2026-12-29T06:00:00+00:00",
        "level": "warning",
        "logger": "app.routers.tools",
        "message": "Upstream rate limit hit",
        "request_id": "req-abc-123",
        "context": {
            "path": "/api/tools/weather",
            "status_code": 429,
        },
    }
    assert body["items"][1]["request_id"] == "req-err-456"
    assert body["items"][1]["context"]["error"] == "boom"
    assert body["items"][1]["context"]["error_type"] == "RuntimeError"


@pytest.mark.asyncio
async def test_push_logs_chunks_batches_over_500_items() -> None:
    chunk_sizes: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        chunk_sizes.append(len(payload["items"]))
        return httpx.Response(200, json={"ok": True, "accepted": len(payload["items"])})

    entries = [
        _sample_log_entry(message=f"log-{idx}")
        for idx in range(MAX_INGEST_BATCH_ITEMS + 25)
    ]
    ok = await push_logs(
        entries,
        settings=_configured_settings(),
        transport=httpx.MockTransport(handler),
    )

    assert ok is True
    assert chunk_sizes == [MAX_INGEST_BATCH_ITEMS, 25]


@pytest.mark.asyncio
async def test_push_audit_events_payload_and_auth() -> None:
    captured: list[tuple[str, str, dict[str, str], dict[str, Any]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(
            (
                request.method,
                str(request.url),
                dict(request.headers),
                json.loads(request.content.decode("utf-8")),
            ),
        )
        return httpx.Response(
            200,
            json={
                "ok": True,
                "serviceId": "portfolio-glorng",
                "kind": "audit_events",
                "accepted": 1,
                "duplicates": 0,
            },
        )

    ok = await push_audit_events(
        [_sample_audit_event()],
        settings=_configured_settings(),
        transport=httpx.MockTransport(handler),
    )

    assert ok is True
    assert len(captured) == 1
    method, url, headers, body = captured[0]
    assert method == "POST"
    assert url == "http://swarm-board:8787/api/ingest/audit"
    assert headers["authorization"] == "Bearer ingest-secret-token"
    assert body == {
        "serviceId": "portfolio-glorng",
        "items": [
            {
                "id": 42,
                "timestamp": "2026-12-29T06:05:00+00:00",
                "category": "domain",
                "action": "task.created",
                "actor": "user:7",
                "resource_type": "task",
                "resource_id": "99",
                "request_id": "req-audit-999",
                "context": {
                    "source": "web_admin",
                    "actor_type": "user",
                    "actor_id": 7,
                    "metadata": {"title": "Ship telemetry"},
                },
            },
        ],
    }


@pytest.mark.asyncio
async def test_push_fails_open_on_500_and_timeout(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def handler_500(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="internal_error")

    def handler_timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    settings = _configured_settings()

    ok_500 = await push_logs(
        [_sample_log_entry()],
        settings=settings,
        transport=httpx.MockTransport(handler_500),
    )
    ok_timeout = await push_audit_events(
        [_sample_audit_event()],
        settings=settings,
        transport=httpx.MockTransport(handler_timeout),
    )

    assert ok_500 is False
    assert ok_timeout is False

    warnings = [
        json.loads(line)
        for line in capsys.readouterr().err.splitlines()
        if line.strip()
    ]
    ingest_warnings = [
        item for item in warnings if item.get("logger") == "app.core.telemetry_ingest"
    ]
    assert len(ingest_warnings) == 2
    first, second = ingest_warnings
    assert first["level"] == "warning"
    assert first["kind"] == "logs"
    assert second["level"] == "warning"
    assert second["kind"] == "audit"
    assert second["error_type"] == "ReadTimeout"


def test_enqueue_skips_httpx_ingest_self_logs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    activate_env_file(
        monkeypatch,
        scenario_env(
            tmp_path,
            APP_LOG_PERSIST_MIN_LEVEL="INFO",
            SWARM_BOARD_INGEST_URL="http://swarm-board:8787",
            SWARM_BOARD_INGEST_TOKEN="ingest-token",
        ),
    )
    app_log_persist._drain_queue()
    try:
        app_log_persist.enqueue_log_entry(
            _sample_log_entry(
                level="info",
                logger="httpx._client",
                message='HTTP Request: POST http://swarm-board:8787/api/ingest/logs "HTTP/1.1 200 OK"',
            ),
        )
        assert app_log_persist._drain_queue() == []
    finally:
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_app_log_push_runs_when_mongo_persist_disabled(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Turning APP_LOG_PERSIST_ENABLED=false stops Mongo writes but keeps swarm-board push."""
    activate_env_file(
        monkeypatch,
        scenario_env(
            tmp_path,
            APP_LOG_PERSIST_ENABLED="false",
            APP_LOG_PERSIST_MIN_LEVEL="WARNING",
            SWARM_BOARD_INGEST_URL="http://swarm-board:8787",
            SWARM_BOARD_INGEST_TOKEN="ingest-token",
        ),
    )
    app_log_persist._drain_queue()

    pushed_batches: list[list[dict[str, Any]]] = []

    async def fake_push_logs(
        entries: list[dict[str, Any]],
        *,
        settings: Settings | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> bool:
        pushed_batches.append(entries)
        return True

    def fail_if_mongo_called() -> Any:
        raise AssertionError(
            "MongoDB should not be called when APP_LOG_PERSIST_ENABLED=false"
        )

    monkeypatch.setattr(app_log_persist, "push_logs", fake_push_logs)
    monkeypatch.setattr("app.core.mongodb.get_mongodb_database", fail_if_mongo_called)

    try:
        app_log_persist.enqueue_log_entry(_sample_log_entry(level="info"))
        assert app_log_persist._drain_queue() == []

        app_log_persist.enqueue_log_entry(_sample_log_entry(level="warning"))
        queued = app_log_persist._drain_queue()
        assert len(queued) == 1

        await app_log_persist._flush_batch(queued)
        assert len(pushed_batches) == 1
        assert pushed_batches[0][0]["request_id"] == "req-abc-123"
    finally:
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_audit_service_record_pushes_non_blocking_with_request_id(
    registry: DatabaseRegistry,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    activate_env_file(
        monkeypatch,
        scenario_env(
            tmp_path,
            SWARM_BOARD_INGEST_URL="http://swarm-board:8787",
            SWARM_BOARD_INGEST_TOKEN="audit-secret",
        ),
    )
    drain_audit_queue()

    received: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        received.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"ok": True, "accepted": 1})

    transport = httpx.MockTransport(handler)
    original_enqueue = telemetry_ingest.enqueue_audit_event

    def patched_enqueue(event: AuditEvent) -> bool:
        return original_enqueue(event, transport=transport)

    monkeypatch.setattr("app.services.audit.enqueue_audit_event", patched_enqueue)

    token = request_id_var.set("req-corr-777")
    try:
        svc = AuditService(registry)
        saved = await svc.record(
            AuditRecord(
                category=AuditCategory.SECURITY,
                action="auth.login",
                actor_type=AuditActorType.USER,
                actor_id=12,
                source=AuditSource.WEB,
                resource_type="session",
                resource_id=3,
            ),
        )
        await drain_pending_audit_tasks()
    finally:
        request_id_var.reset(token)
        get_settings.cache_clear()

    assert saved.request_id == "req-corr-777"
    assert len(received) == 1
    assert received[0]["serviceId"] == "portfolio-glorng"
    assert received[0]["items"][0]["action"] == "auth.login"
    assert received[0]["items"][0]["request_id"] == "req-corr-777"


@pytest.mark.asyncio
async def test_push_serializes_non_json_primitive_context_and_metadata() -> None:
    captured: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"ok": True, "accepted": 1})

    settings = _configured_settings()
    transport = httpx.MockTransport(handler)

    ok_logs = await push_logs(
        [
            _sample_log_entry(
                artifact_path=Path("artifacts/example.txt"),
                when=datetime(2026, 12, 29, 7, 0, 0, tzinfo=UTC),
            ),
        ],
        settings=settings,
        transport=transport,
    )
    ok_audit = await push_audit_events(
        [
            _sample_audit_event(
                metadata_={"exported_at": datetime(2026, 12, 29, 7, 0, 0, tzinfo=UTC)},
            ),
        ],
        settings=settings,
        transport=transport,
    )

    assert ok_logs is True
    assert ok_audit is True
    assert len(captured) == 2
    assert (
        captured[0]["items"][0]["context"]["artifact_path"] == "artifacts/example.txt"
    )
    assert captured[1]["items"][0]["context"]["metadata"]["exported_at"] == (
        "2026-12-29 07:00:00+00:00"
    )
