"""Google Calendar sync service."""

import asyncio
import threading
from datetime import timedelta
from typing import Any

import google_auth_httplib2
import httplib2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.core.logging import logger
from app.core.utils import as_utc, calendar_datetime
from app.db.documents.credential import GoogleCredential
from app.db.documents.task import GoogleSyncQueue, SyncAction, Task
from app.db.registry import DatabaseRegistry
from app.services.google_credentials import read_google_refresh_token
from app.settings import get_settings

GOOGLE_API_TIMEOUT_SECONDS = 30
_SERVICE_CACHE_LOCK = threading.Lock()
_SERVICE_CACHE: dict[tuple[int, str, str], tuple[Credentials, Any]] = {}


class _TimeoutRequest(Request):
    """Google Auth transport request enforcing a default HTTP timeout."""

    def __call__(self, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        kwargs.setdefault("timeout", GOOGLE_API_TIMEOUT_SECONDS)
        return super().__call__(*args, **kwargs)


def _clear_service_cache() -> None:
    """Drop cached Google Calendar services (intended for tests)."""
    with _SERVICE_CACHE_LOCK:
        _SERVICE_CACHE.clear()


def _build_service(cred: GoogleCredential) -> object:
    """Authenticate and return a cached Google Calendar API service."""
    settings = get_settings()
    cache_key = (cred.id, cred.calendar_id, cred.refresh_token)
    with _SERVICE_CACHE_LOCK:
        cached = _SERVICE_CACHE.get(cache_key)
        if cached is not None:
            credentials, service = cached
            if credentials.valid and not credentials.expired:
                return service
            credentials.refresh(_TimeoutRequest())
            return service

    credentials = Credentials(
        token=None,
        refresh_token=read_google_refresh_token(cred.refresh_token),
        token_uri="https://oauth2.googleapis.com/token",  # noqa: S106
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
    )
    credentials.refresh(_TimeoutRequest())
    authorized_http = google_auth_httplib2.AuthorizedHttp(
        credentials,
        http=httplib2.Http(timeout=GOOGLE_API_TIMEOUT_SECONDS),
    )
    service = build("calendar", "v3", http=authorized_http, cache_discovery=False)
    with _SERVICE_CACHE_LOCK:
        _SERVICE_CACHE[cache_key] = (credentials, service)
    return service


DEFAULT_EVENT_MINUTES = 30
# Google Calendar API popup reminder override cap (4 weeks).
MAX_POPUP_REMINDER_MINUTES = 40_320


def _google_event_id_for_task(task_id: int) -> str:
    """Return a deterministic base32hex Google Calendar event ID for idempotency."""
    # Every letter in "glorngtask" is in [a-v] (base32hex).
    return f"glorngtask{task_id}"


def _build_event_body(
    task: Task,
    *,
    reminder_minutes: list[int] | None = None,
) -> dict[str, object]:
    """Build Google Calendar event body from task."""
    start_dt = as_utc(task.scheduled_at)
    end_dt = start_dt + timedelta(minutes=DEFAULT_EVENT_MINUTES)
    scheduled = calendar_datetime(start_dt)
    end = calendar_datetime(end_dt)
    minutes = reminder_minutes if reminder_minutes is not None else []
    body: dict[str, object] = {
        "summary": task.title,
        "start": {"dateTime": scheduled, "timeZone": "UTC"},
        "end": {"dateTime": end, "timeZone": "UTC"},
        "reminders": {
            "useDefault": False,
            "overrides": [
                # Include 0 so Calendar fires with the at-start Telegram ping.
                {"method": "popup", "minutes": m}
                for m in minutes
                if m >= 0
            ],
        },
    }
    if task.description:
        body["description"] = task.description
    if task.location:
        body["location"] = task.location
    return body


def _create_event_sync(
    cred: GoogleCredential,
    task: Task,
    reminder_minutes: list[int] | None = None,
) -> str:
    service = _build_service(cred)
    event_id = _google_event_id_for_task(task.id)
    body = _build_event_body(task, reminder_minutes=reminder_minutes)
    body["id"] = event_id
    try:
        event = (
            service.events()
            .insert(
                calendarId=cred.calendar_id,
                body=body,
            )
            .execute()
        )
        return event["id"]
    except HttpError as exc:
        if getattr(exc, "status_code", None) == 409 or (
            getattr(exc, "resp", None) is not None and exc.resp.status == 409
        ):
            return event_id
        raise


def _update_event_sync(
    cred: GoogleCredential,
    task: Task,
    event_id: str,
    reminder_minutes: list[int] | None = None,
) -> None:
    service = _build_service(cred)
    service.events().update(
        calendarId=cred.calendar_id,
        eventId=event_id,
        body=_build_event_body(task, reminder_minutes=reminder_minutes),
    ).execute()


def _delete_event_sync(
    cred: GoogleCredential,
    event_id: str,
) -> None:
    service = _build_service(cred)
    try:
        service.events().delete(
            calendarId=cred.calendar_id,
            eventId=event_id,
        ).execute()
    except HttpError as exc:
        status = getattr(exc, "status_code", None)
        if status is None and getattr(exc, "resp", None) is not None:
            status = exc.resp.status
        if status in {404, 410}:
            logger.info(
                "Calendar event already absent on delete",
                context={"event_id": event_id, "status": status},
            )
            return
        raise


async def _reminder_minutes_for_task(
    registry: DatabaseRegistry,
    task: Task,
) -> list[int]:
    """Derive Google popup lead times from unsent Telegram reminders."""
    if registry.tasks is None:
        msg = "Task repository is not configured"
        raise RuntimeError(msg)
    reminders = await registry.tasks.list_reminders_for_task(task.id)
    scheduled = as_utc(task.scheduled_at)
    minutes: list[int] = []
    seen: set[int] = set()
    for rem in reminders:
        if rem.sent:
            continue
        delta_minutes = int((scheduled - as_utc(rem.remind_at)).total_seconds() // 60)
        if (
            0 <= delta_minutes <= MAX_POPUP_REMINDER_MINUTES
            and delta_minutes not in seen
        ):
            seen.add(delta_minutes)
            minutes.append(delta_minutes)
    return minutes


async def sync_task_to_google(
    registry: DatabaseRegistry,
    queue_item: GoogleSyncQueue,
) -> str | None:
    """Process a single sync queue item.

    Returns ``None`` on success, or a skip reason when the item cannot be
    synced yet (so the worker can mark it failed and allow admin retry).
    """
    if registry.tasks is None or registry.credentials is None:
        msg = "Task or credential repository is not initialized"
        raise RuntimeError(msg)

    task = await registry.tasks.get_or_none(queue_item.task_id)
    if not task:
        if queue_item.action == SyncAction.DELETE and queue_item.google_event_id:
            allowed_user_id = get_settings().TELEGRAM_ALLOWED_USER_ID
            if allowed_user_id:
                cred = await registry.credentials.get_google_for_telegram_user(
                    allowed_user_id,
                )
                if not cred:
                    logger.info(
                        "Sync: no Google credentials",
                        context={"telegram_user_id": allowed_user_id},
                    )
                    return "No Google credentials"
                await asyncio.to_thread(
                    _delete_event_sync,
                    cred,
                    queue_item.google_event_id,
                )
                logger.info(
                    "Calendar event deleted for absent task",
                    context={
                        "task_id": queue_item.task_id,
                        "event_id": queue_item.google_event_id,
                    },
                )
                return None
        logger.warning(
            "Sync: task not found",
            context={"task_id": queue_item.task_id},
        )
        return "Task not found"

    cred = await registry.credentials.get_google_for_telegram_user(
        task.telegram_user_id,
    )
    if not cred:
        logger.info(
            "Sync: no Google credentials",
            context={"telegram_user_id": task.telegram_user_id},
        )
        return "No Google credentials"

    reminder_minutes = await _reminder_minutes_for_task(registry, task)

    if queue_item.action == SyncAction.CREATE:
        event_id = await asyncio.to_thread(
            _create_event_sync,
            cred,
            task,
            reminder_minutes,
        )
        await registry.tasks.update_fields(task.id, google_event_id=event_id)
        logger.info(
            "Calendar event created",
            context={"task_id": task.id, "event_id": event_id},
        )

    elif queue_item.action == SyncAction.UPDATE:
        event_id = queue_item.google_event_id or task.google_event_id
        if event_id:
            await asyncio.to_thread(
                _update_event_sync,
                cred,
                task,
                event_id,
                reminder_minutes,
            )
            logger.info(
                "Calendar event updated",
                context={"task_id": task.id, "event_id": event_id},
            )

    elif queue_item.action == SyncAction.DELETE:
        event_id = queue_item.google_event_id or task.google_event_id
        if event_id:
            await asyncio.to_thread(
                _delete_event_sync,
                cred,
                event_id,
            )
            logger.info(
                "Calendar event deleted",
                context={"task_id": task.id, "event_id": event_id},
            )

    return None
