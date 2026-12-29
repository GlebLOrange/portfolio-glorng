"""Non-blocking push telemetry shipper for swarm-board /api/ingest/{logs,audit}."""

from __future__ import annotations

import asyncio
import json
import queue
import sys
from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal

import httpx

if TYPE_CHECKING:
    from app.db.documents.audit import AuditEvent
    from app.settings import Settings

MAX_INGEST_BATCH_ITEMS = 500
AUDIT_QUEUE_MAX = 2_000
AUDIT_BATCH_SIZE = 50

_LOG_RESERVED_KEYS = frozenset(
    {
        "timestamp",
        "level",
        "message",
        "logger",
        "request_id",
    },
)

_audit_queue: queue.Queue[AuditEvent] = queue.Queue(maxsize=AUDIT_QUEUE_MAX)
_audit_worker_active = False
_audit_wakeup_cb: Callable[[], None] | None = None
_pending_audit_tasks: set[asyncio.Task[None]] = set()


def _write_ingest_warning(message: str, **details: object) -> None:
    """Write a structured warning directly to stderr (never recurses into Loguru)."""
    payload: dict[str, Any] = {
        "level": "warning",
        "logger": "app.core.telemetry_ingest",
        "message": message,
        **{k: v for k, v in details.items() if v is not None},
    }
    sys.stderr.write(json.dumps(payload, default=str) + "\n")


def _extract_request_id(entry: dict[str, Any]) -> str | None:
    raw = entry.get("request_id")
    if raw is not None and str(raw).strip():
        return str(raw).strip()
    ctx = entry.get("context")
    if isinstance(ctx, dict) and ctx.get("request_id") is not None:
        nested = str(ctx["request_id"]).strip()
        if nested:
            return nested
    return None


def format_log_ingest_item(entry: dict[str, Any]) -> dict[str, Any]:
    """Map an internal structured log dict to swarm-board /api/ingest/logs schema."""
    request_id = _extract_request_id(entry)
    raw_ts = entry.get("timestamp")
    ts = raw_ts.isoformat() if isinstance(raw_ts, datetime) else raw_ts

    context = {
        key: value
        for key, value in entry.items()
        if key not in _LOG_RESERVED_KEYS and value is not None
    }

    item: dict[str, Any] = {
        "level": str(entry.get("level", "info")).lower(),
        "logger": str(entry.get("logger", "glorng")),
        "message": str(entry.get("message", "")),
    }
    if ts is not None:
        item["timestamp"] = str(ts)
    if request_id is not None:
        item["request_id"] = request_id
    if context:
        item["context"] = context
    return item


def format_audit_ingest_item(event: AuditEvent) -> dict[str, Any]:
    """Map an AuditEvent to swarm-board /api/ingest/audit schema."""
    actor = (
        f"{event.actor_type}:{event.actor_id}"
        if event.actor_id is not None
        else event.actor_type
    )
    context: dict[str, Any] = {
        "source": event.source,
        "actor_type": event.actor_type,
    }
    if event.actor_id is not None:
        context["actor_id"] = event.actor_id
    if event.metadata_:
        context["metadata"] = event.metadata_

    item: dict[str, Any] = {
        "timestamp": event.occurred_at.isoformat(),
        "category": event.category,
        "action": event.action,
        "actor": actor,
        "context": context,
    }
    if event.id:
        item["id"] = event.id
    if event.resource_type is not None:
        item["resource_type"] = event.resource_type
    if event.resource_id is not None:
        item["resource_id"] = str(event.resource_id)
    if event.request_id is not None:
        item["request_id"] = event.request_id
    return item


def _resolve_settings(settings: Settings | None) -> Settings:
    if settings is not None:
        return settings
    from app.settings import get_settings

    return get_settings()


async def _post_ingest_chunks(
    kind: Literal["logs", "audit"],
    items: list[dict[str, Any]],
    *,
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> bool:
    """POST formatted telemetry items to swarm-board in <=500-item chunks.

    Strictly fail-open: logs a warning to stderr and returns False on any error.
    """
    if not items:
        return False

    cfg = _resolve_settings(settings)
    if not cfg.swarm_board_ingest_enabled():
        return False

    base_url = cfg.SWARM_BOARD_INGEST_URL.strip().rstrip("/")
    token = cfg.SWARM_BOARD_INGEST_TOKEN.strip()
    service_id = cfg.SWARM_BOARD_INGEST_SERVICE_ID.strip() or "portfolio-glorng"
    timeout = max(0.1, float(cfg.SWARM_BOARD_INGEST_TIMEOUT_SECONDS))
    endpoint = f"{base_url}/api/ingest/{kind}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    all_ok = True
    try:
        async with httpx.AsyncClient(timeout=timeout, transport=transport) as client:
            for offset in range(0, len(items), MAX_INGEST_BATCH_ITEMS):
                chunk = items[offset : offset + MAX_INGEST_BATCH_ITEMS]
                payload = json.dumps(
                    {"serviceId": service_id, "items": chunk},
                    default=str,
                ).encode("utf-8")
                response = await client.post(
                    endpoint,
                    headers=headers,
                    content=payload,
                )
                response.raise_for_status()
    except Exception as exc:
        all_ok = False
        _write_ingest_warning(
            "Swarm Board telemetry push failed",
            kind=kind,
            endpoint=endpoint,
            item_count=len(items),
            error=str(exc),
            error_type=type(exc).__name__,
        )
    return all_ok


async def push_logs(
    entries: list[dict[str, Any]],
    *,
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> bool:
    """Batch-push structured app logs to swarm-board POST /api/ingest/logs."""
    if not entries:
        return False
    items = [format_log_ingest_item(entry) for entry in entries]
    return await _post_ingest_chunks(
        "logs",
        items,
        settings=settings,
        transport=transport,
    )


async def push_audit_events(
    events: list[AuditEvent],
    *,
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> bool:
    """Batch-push audit events to swarm-board POST /api/ingest/audit."""
    if not events:
        return False
    items = [format_audit_ingest_item(event) for event in events]
    return await _post_ingest_chunks(
        "audit",
        items,
        settings=settings,
        transport=transport,
    )


def set_audit_worker_state(
    *,
    active: bool,
    wakeup: Callable[[], None] | None = None,
) -> None:
    """Register or clear the background telemetry worker for audit batching."""
    global _audit_worker_active, _audit_wakeup_cb
    _audit_worker_active = active
    _audit_wakeup_cb = wakeup if active else None


def drain_audit_queue(*, max_items: int | None = None) -> list[AuditEvent]:
    """Drain queued audit events without blocking."""
    events: list[AuditEvent] = []
    while max_items is None or len(events) < max_items:
        try:
            events.append(_audit_queue.get_nowait())
        except queue.Empty:
            break
    return events


async def _push_audit_background(
    events: list[AuditEvent],
    *,
    settings: Settings,
    transport: httpx.AsyncBaseTransport | None = None,
) -> None:
    await push_audit_events(events, settings=settings, transport=transport)


def enqueue_audit_event(
    event: AuditEvent,
    *,
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> bool:
    """Schedule a non-blocking audit push to swarm-board (no-op when unconfigured)."""
    cfg = _resolve_settings(settings)
    if not cfg.swarm_board_ingest_enabled():
        return False

    if _audit_worker_active and transport is None:
        try:
            _audit_queue.put_nowait(event)
        except queue.Full:
            try:
                _audit_queue.get_nowait()
                _audit_queue.put_nowait(event)
            except (queue.Empty, queue.Full):
                pass
        if _audit_wakeup_cb is not None:
            _audit_wakeup_cb()
        return True

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return False

    task = loop.create_task(
        _push_audit_background([event], settings=cfg, transport=transport),
    )
    _pending_audit_tasks.add(task)
    task.add_done_callback(_pending_audit_tasks.discard)
    return True


async def drain_pending_audit_tasks() -> None:
    """Await any in-flight fire-and-forget audit push tasks (shutdown / tests)."""
    if not _pending_audit_tasks:
        return
    tasks = list(_pending_audit_tasks)
    await asyncio.gather(*tasks, return_exceptions=True)
