"""Turnstile verification and multi-job maintenance control."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import uuid
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any, Literal

import httpx
from redis.exceptions import RedisError

from app.core.email import get_email_backend, render_plain_text
from app.core.exceptions import ApiError, ConflictError, ForbiddenError
from app.core.redis import cache_set_nx, get_redis_client, security_delete
from app.core.redis_keys import MAINTENANCE_LOCK_KEY, MAINTENANCE_STATUS_KEY
from app.db.documents.audit import AuditActorType, AuditCategory, AuditSource
from app.db.registry import DatabaseRegistry
from app.schemas.maintenance import MaintenanceJob, MaintenanceJobOutcome
from app.services.audit import AuditRecord, AuditService
from app.settings import Settings

logger = logging.getLogger(__name__)

TURNSTILE_SITEVERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
MaintenanceStatus = Literal["idle", "running", "ok", "failed"]
_HOST_JOBS: frozenset[MaintenanceJob] = frozenset({"backup", "stale"})
_INPROC_JOBS: frozenset[MaintenanceJob] = frozenset({"sync", "cleanup", "seed"})

# Backup can run many minutes; refresh the lock while the job is still alive.
_LOCK_TTL_SECONDS = 3600
_LOCK_REFRESH_SECONDS = 60
_REPORT_CAP_BYTES = 8192

# Local to the worker that owns the running job (process handle / task).
_process: asyncio.subprocess.Process | None = None
_watch_task: asyncio.Task[None] | None = None
_lock_token: str | None = None


@dataclass(frozen=True, slots=True)
class MaintenanceSnapshot:
    """Shared maintenance panel state (Redis-backed)."""

    status: MaintenanceStatus
    detail: str
    job: str = ""
    report: str = ""
    last_outcomes: dict[str, MaintenanceJobOutcome] = field(default_factory=dict)


async def reset_maintenance_state() -> None:
    """Clear in-process handles and Redis status (tests only)."""
    global _process, _watch_task, _lock_token
    task = _watch_task
    _process = None
    _watch_task = None
    _lock_token = None
    if task is not None and not task.done():
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
    try:
        client = get_redis_client()
        await client.delete(MAINTENANCE_STATUS_KEY)
        await client.delete(MAINTENANCE_LOCK_KEY)
    except RedisError, RuntimeError:
        return


def _empty_snapshot() -> MaintenanceSnapshot:
    return MaintenanceSnapshot(status="idle", detail="")


def _parse_outcomes(raw: object) -> dict[str, MaintenanceJobOutcome]:
    if not isinstance(raw, dict):
        return {}
    out: dict[str, MaintenanceJobOutcome] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not isinstance(value, dict):
            continue
        status = value.get("status")
        if status not in ("ok", "failed"):
            continue
        out[key] = MaintenanceJobOutcome(
            status=status,
            detail=str(value.get("detail") or ""),
            report=str(value.get("report") or ""),
        )
    return out


def _snapshot_from_payload(payload: dict[str, Any]) -> MaintenanceSnapshot:
    raw_status = payload.get("status")
    status: Literal["idle", "running", "ok", "failed"] = (
        raw_status
        if raw_status in ("idle", "running", "ok", "failed")
        else "idle"
    )
    return MaintenanceSnapshot(
        status=status,
        detail=str(payload.get("detail") or ""),
        job=str(payload.get("job") or ""),
        report=str(payload.get("report") or ""),
        last_outcomes=_parse_outcomes(payload.get("last_outcomes")),
    )


def _payload_from_snapshot(snap: MaintenanceSnapshot) -> dict[str, Any]:
    return {
        "status": snap.status,
        "detail": snap.detail,
        "job": snap.job,
        "report": snap.report,
        "last_outcomes": {
            key: outcome.model_dump() for key, outcome in snap.last_outcomes.items()
        },
    }


async def get_maintenance_snapshot() -> MaintenanceSnapshot:
    """Return the current status snapshot from Redis."""
    try:
        raw = await get_redis_client().get(MAINTENANCE_STATUS_KEY)
    except RedisError, RuntimeError:
        return _empty_snapshot()
    if not raw:
        return _empty_snapshot()
    try:
        payload = json.loads(raw)
    except TypeError, ValueError:
        return _empty_snapshot()
    if not isinstance(payload, dict):
        return _empty_snapshot()
    return _snapshot_from_payload(payload)


async def _write_snapshot(snap: MaintenanceSnapshot) -> None:
    """Persist panel state. Raises RedisError/RuntimeError on failure."""
    await get_redis_client().set(
        MAINTENANCE_STATUS_KEY,
        json.dumps(_payload_from_snapshot(snap)),
        ex=_LOCK_TTL_SECONDS * 2,
    )


async def _acquire_lock() -> str:
    """Claim the single-flight lock. Returns lock token or raises."""
    token = uuid.uuid4().hex
    claimed = await cache_set_nx(MAINTENANCE_LOCK_KEY, token, _LOCK_TTL_SECONDS)
    if claimed is None:
        raise ApiError(503, "Maintenance lock store is unavailable")
    if claimed is False:
        raise ConflictError("maintenance is already running. wait for it to finish")
    return token


async def _refresh_lock(token: str) -> None:
    """Extend lock TTL while the owning worker still holds the token."""
    try:
        client = get_redis_client()
        current = await client.get(MAINTENANCE_LOCK_KEY)
        if current == token:
            await client.expire(MAINTENANCE_LOCK_KEY, _LOCK_TTL_SECONDS)
    except RedisError, RuntimeError:
        logger.warning("maintenance lock refresh failed", exc_info=True)


async def _release_lock(token: str) -> None:
    """Drop the lock only if we still own it."""
    try:
        client = get_redis_client()
        current = await client.get(MAINTENANCE_LOCK_KEY)
        if current == token:
            await security_delete(MAINTENANCE_LOCK_KEY)
    except RedisError, RuntimeError:
        logger.warning("maintenance lock release failed", exc_info=True)


def maintenance_seed_allowed(settings: Settings) -> bool:
    """Whether the seed job may run from the admin panel."""
    if settings.MAINTENANCE_SEED_ENABLED:
        return True
    return settings.APP_ENV != "production"


async def verify_turnstile_token(
    settings: Settings,
    token: str,
    *,
    remote_ip: str | None = None,
) -> None:
    """Verify a Turnstile token with Cloudflare siteverify."""
    secret = settings.TURNSTILE_SECRET_KEY.strip()
    if not secret or not settings.TURNSTILE_SITE_KEY.strip():
        raise ApiError(503, "Turnstile is not configured")
    cleaned = token.strip()
    if not cleaned:
        raise ApiError(400, "Turnstile token is required")

    payload: dict[str, str] = {"secret": secret, "response": cleaned}
    if remote_ip:
        payload["remoteip"] = remote_ip

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(TURNSTILE_SITEVERIFY_URL, data=payload)
            resp.raise_for_status()
            body = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Turnstile siteverify failed", exc_info=exc)
        raise ApiError(502, "Could not verify captcha") from exc

    if not bool(body.get("success")):
        raise ApiError(400, "Captcha verification failed")


async def _send_report_email(
    settings: Settings,
    job: str,
    *,
    ok: bool,
    report: str,
) -> None:
    """Email ALLOWED_EMAIL with the job outcome. Never fails the job."""
    status_label = "ok" if ok else "failed"
    subject = f"Maintenance {job}: {status_label}"
    lines = [line for line in report.splitlines() if line.strip()] or [
        report or status_label
    ]
    plain = render_plain_text(subject, lines)
    html_body = "".join(
        f'<p style="margin:0 0 8px;font-family:monospace;font-size:13px;">'
        f"{escape(line)}</p>"
        for line in lines
    )
    html = (
        '<!DOCTYPE html><html><body style="margin:0;padding:16px;'
        'background:#111827;color:#d1d5db;">'
        f'<h1 style="font-size:18px;">{escape(subject)}</h1>{html_body}</body></html>'
    )
    try:
        await get_email_backend().send(settings.ALLOWED_EMAIL, subject, html, plain)
    except Exception:
        logger.warning(
            "maintenance report email failed",
            exc_info=True,
            extra={"job": job, "ok": ok},
        )


async def _record_audit(
    registry: DatabaseRegistry | None,
    job: str,
    *,
    ok: bool,
    actor_id: int | None,
) -> None:
    """Best-effort system audit for a finished maintenance job."""
    if registry is None:
        return
    try:
        await AuditService(registry).record(
            AuditRecord(
                category=AuditCategory.SYSTEM,
                action="maintenance.run",
                actor_type=AuditActorType.USER,
                actor_id=actor_id,
                source=AuditSource.WEB_ADMIN,
                resource_type="maintenance",
                metadata={"job": job, "ok": ok},
            ),
        )
    except Exception:
        logger.warning(
            "maintenance audit failed",
            exc_info=True,
            extra={"job": job, "ok": ok},
        )


def _cap_report(text: str) -> str:
    encoded = text.encode("utf-8", errors="replace")
    if len(encoded) <= _REPORT_CAP_BYTES:
        return text
    return encoded[-_REPORT_CAP_BYTES:].decode("utf-8", errors="replace")


async def _finish(
    settings: Settings,
    job: str,
    *,
    ok: bool,
    detail: str,
    report: str,
    lock_token: str,
    registry: DatabaseRegistry | None,
    actor_id: int | None,
) -> None:
    """Set terminal status, release lock, audit, and email the operator."""
    global _lock_token
    capped = _cap_report(report)
    previous = await get_maintenance_snapshot()
    last = dict(previous.last_outcomes)
    last[job] = MaintenanceJobOutcome(
        status="ok" if ok else "failed",
        detail=detail,
        report=capped,
    )
    snap = MaintenanceSnapshot(
        status="ok" if ok else "failed",
        detail=detail,
        job=job,
        report=capped,
        last_outcomes=last,
    )
    try:
        await _write_snapshot(snap)
    except RedisError, RuntimeError:
        logger.warning("maintenance status write failed on finish", exc_info=True)
    await _release_lock(lock_token)
    if _lock_token == lock_token:
        _lock_token = None
    await _record_audit(registry, job, ok=ok, actor_id=actor_id)
    await _send_report_email(settings, job, ok=ok, report=capped)


async def _read_capped_stderr(stream: asyncio.StreamReader | None) -> str:
    """Drain stderr so the host script cannot block on a full pipe."""
    if stream is None:
        return ""
    buf = bytearray()
    while True:
        chunk = await stream.read(1024)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > _REPORT_CAP_BYTES * 2:
            buf = buf[-_REPORT_CAP_BYTES:]
    return bytes(buf[-_REPORT_CAP_BYTES:]).decode("utf-8", errors="replace")


async def _watch_process(
    proc: asyncio.subprocess.Process,
    settings: Settings,
    job: str,
    *,
    lock_token: str,
    registry: DatabaseRegistry | None,
    actor_id: int | None,
) -> None:
    """Drain stderr, refresh the lock, and update status when the script exits."""
    global _process

    async def _refresh_loop() -> None:
        while True:
            await asyncio.sleep(_LOCK_REFRESH_SECONDS)
            await _refresh_lock(lock_token)

    refresh_task = asyncio.create_task(_refresh_loop())
    read_task = asyncio.create_task(_read_capped_stderr(proc.stderr))
    try:
        code = await proc.wait()
        stderr_tail = await read_task
    finally:
        refresh_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await refresh_task
        if not read_task.done():
            await read_task

    if _process is proc:
        _process = None

    if code == 0:
        report = stderr_tail.strip() or f"{job}: host script finished (exit 0)"
        await _finish(
            settings,
            job,
            ok=True,
            detail=f"{job} finished",
            report=report,
            lock_token=lock_token,
            registry=registry,
            actor_id=actor_id,
        )
        return

    report = stderr_tail.strip() or f"{job}: host script failed (exit {code})"
    logger.error("maintenance job %s exited with code %s", job, code)
    await _finish(
        settings,
        job,
        ok=False,
        detail=(
            f"{job} failed (exit {code}). check the server log before running it again"
        ),
        report=report,
        lock_token=lock_token,
        registry=registry,
        actor_id=actor_id,
    )


async def _run_inproc_job(
    settings: Settings,
    job: MaintenanceJob,
    *,
    lock_token: str,
    registry: DatabaseRegistry | None,
    actor_id: int | None,
) -> None:
    """Run sync, cleanup, or seed inside the API process."""

    async def _refresh_loop() -> None:
        while True:
            await asyncio.sleep(_LOCK_REFRESH_SECONDS)
            await _refresh_lock(lock_token)

    refresh_task = asyncio.create_task(_refresh_loop())
    try:
        if job == "sync":
            from app.workers.tasks import process_sync_queue

            await process_sync_queue()
            report = "sync: drained pending calendar queue batch (max 10)"
        elif job == "cleanup":
            from app.workers.tasks import (
                cleanup_expired_shares,
                cleanup_health_results,
                cleanup_old_tasks,
            )

            await cleanup_old_tasks()
            await cleanup_expired_shares()
            await cleanup_health_results()
            report = "cleanup: old tasks, expired shares, health results"
        elif job == "seed":
            from app.db.seed import seed

            await seed()
            report = "seed: admin + demo mock data applied"
        else:
            report = f"{job}: unknown in-process job"
            await _finish(
                settings,
                job,
                ok=False,
                detail=report,
                report=report,
                lock_token=lock_token,
                registry=registry,
                actor_id=actor_id,
            )
            return

        await _finish(
            settings,
            job,
            ok=True,
            detail=f"{job} finished",
            report=report,
            lock_token=lock_token,
            registry=registry,
            actor_id=actor_id,
        )
    except Exception as exc:
        logger.exception("maintenance in-process job %s failed", job)
        report = f"{job}: failed — {exc!s}"[:500]
        await _finish(
            settings,
            job,
            ok=False,
            detail=f"{job} failed. check the server log before running it again",
            report=report,
            lock_token=lock_token,
            registry=registry,
            actor_id=actor_id,
        )
    finally:
        refresh_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await refresh_task


async def start_maintenance(
    settings: Settings,
    job: MaintenanceJob,
    *,
    registry: DatabaseRegistry | None = None,
    actor_id: int | None = None,
) -> MaintenanceSnapshot:
    """Start a named maintenance job (host script or in-process)."""
    global _process, _watch_task, _lock_token

    if not settings.turnstile_configured():
        raise ApiError(503, "Turnstile is not configured")

    if job in _HOST_JOBS:
        if not settings.db_maintenance_ready():
            raise ApiError(
                503,
                "Host maintenance script is not available in this deploy",
            )
        script = Path(settings.DB_MAINTENANCE_SCRIPT.strip())
        if not script.is_file():
            raise ApiError(503, "Database maintenance script is missing")

        lock_token = await _acquire_lock()
        previous = await get_maintenance_snapshot()
        snap = MaintenanceSnapshot(
            status="running",
            detail=f"{job} is running",
            job=job,
            report="",
            last_outcomes=previous.last_outcomes,
        )
        try:
            await _write_snapshot(snap)
        except (RedisError, RuntimeError) as exc:
            await _release_lock(lock_token)
            raise ApiError(503, "Maintenance status store is unavailable") from exc

        cmd = [str(script)]
        if job == "stale":
            cmd.append("--check-stale")
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as exc:
            logger.exception("failed to start maintenance job %s", job)
            await _release_lock(lock_token)
            failed = MaintenanceSnapshot(
                status="failed",
                detail="Could not start maintenance",
                job=job,
                report="",
                last_outcomes=previous.last_outcomes,
            )
            with contextlib.suppress(RedisError, RuntimeError):
                await _write_snapshot(failed)
            raise ApiError(500, "Could not start maintenance") from exc

        _process = proc
        _lock_token = lock_token
        _watch_task = asyncio.create_task(
            _watch_process(
                proc,
                settings,
                job,
                lock_token=lock_token,
                registry=registry,
                actor_id=actor_id,
            ),
        )
        return snap

    if job not in _INPROC_JOBS:
        raise ApiError(400, f"Unknown maintenance job: {job}")

    if job == "seed" and not maintenance_seed_allowed(settings):
        raise ForbiddenError(
            "seed is disabled in production "
            "(set MAINTENANCE_SEED_ENABLED=true to override)"
        )

    lock_token = await _acquire_lock()
    previous = await get_maintenance_snapshot()
    snap = MaintenanceSnapshot(
        status="running",
        detail=f"{job} is running",
        job=job,
        report="",
        last_outcomes=previous.last_outcomes,
    )
    try:
        await _write_snapshot(snap)
    except (RedisError, RuntimeError) as exc:
        await _release_lock(lock_token)
        raise ApiError(503, "Maintenance status store is unavailable") from exc

    _process = None
    _lock_token = lock_token
    _watch_task = asyncio.create_task(
        _run_inproc_job(
            settings,
            job,
            lock_token=lock_token,
            registry=registry,
            actor_id=actor_id,
        ),
    )
    return snap
