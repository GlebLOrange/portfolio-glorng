"""Tests for Google Calendar integration: sync service, queue, callback, worker."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import AsyncClient

from app.core.utils import calendar_datetime
from app.db.documents.task import SyncAction, SyncStatus
from app.db.registry import DatabaseRegistry
from app.services.calendar import _build_event_body, sync_task_to_google
from app.services.task import TaskService, enqueue_calendar_sync
from app.workers.tasks import process_sync_queue
from tests.factories import (
    create_google_credential,
    create_sync_queue_item,
    create_task,
)


async def _reload_sync_item(registry: DatabaseRegistry, item_id: int):
    assert registry.tasks is not None
    items = await registry.tasks.list_pending_sync(limit=100)
    for entry in items:
        if entry.id == item_id:
            return entry
    cursor = registry.mongo_db.google_sync_queue.find({"id": item_id})
    doc = await cursor.to_list(length=1)
    if not doc:
        return None
    from app.db.repositories.task import _sync_from_doc

    return _sync_from_doc(doc[0])


# --- _build_event_body ---


class TestBuildEventBody:
    async def test_minimal_fields(self, registry: DatabaseRegistry) -> None:
        task = await create_task(registry, title="Dentist")
        body = _build_event_body(task)

        assert body["summary"] == "Dentist"
        assert "description" not in body
        assert "location" not in body
        assert body["reminders"] == {"useDefault": False, "overrides": []}

    async def test_all_fields(self, registry: DatabaseRegistry) -> None:
        task = await create_task(
            registry,
            title="Meeting",
            description="Discuss roadmap",
            location="Office",
        )
        body = _build_event_body(task)

        assert body["summary"] == "Meeting"
        assert body["description"] == "Discuss roadmap"
        assert body["location"] == "Office"
        expected_start = calendar_datetime(task.scheduled_at)
        expected_end = calendar_datetime(task.scheduled_at + timedelta(minutes=30))
        assert body["start"]["dateTime"] == expected_start
        assert body["end"]["dateTime"] == expected_end
        assert body["reminders"]["useDefault"] is False

    async def test_reminder_overrides(self, registry: DatabaseRegistry) -> None:
        task = await create_task(registry, title="Call")
        body = _build_event_body(task, reminder_minutes=[30, 60])

        assert body["reminders"] == {
            "useDefault": False,
            "overrides": [
                {"method": "popup", "minutes": 30},
                {"method": "popup", "minutes": 60},
            ],
        }

    async def test_reminder_overrides_include_zero(
        self, registry: DatabaseRegistry
    ) -> None:
        task = await create_task(registry, title="At start")
        body = _build_event_body(task, reminder_minutes=[0, 15])

        assert body["reminders"] == {
            "useDefault": False,
            "overrides": [
                {"method": "popup", "minutes": 0},
                {"method": "popup", "minutes": 15},
            ],
        }

    async def test_empty_reminder_minutes_disables_defaults(
        self, registry: DatabaseRegistry
    ) -> None:
        task = await create_task(registry, title="No nudge")
        body = _build_event_body(task, reminder_minutes=[])

        assert body["reminders"] == {"useDefault": False, "overrides": []}


# --- enqueue_calendar_sync ---


class TestEnqueueCalendarSync:
    @patch("app.workers.tasks.process_sync_queue", new_callable=AsyncMock)
    async def test_creates_pending_entry(
        self,
        mock_process: AsyncMock,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry)
        before = datetime.now(UTC)
        entry = await enqueue_calendar_sync(
            registry, task_id=task.id, action=SyncAction.CREATE
        )

        assert entry.task_id == task.id
        assert entry.action == SyncAction.CREATE
        assert entry.status == SyncStatus.PENDING
        assert entry.next_retry_at is not None
        assert abs((entry.next_retry_at - before).total_seconds()) < 2
        mock_process.assert_awaited_once()

    @patch("app.workers.tasks.process_sync_queue", new_callable=AsyncMock)
    async def test_preserves_google_event_id(
        self,
        mock_process: AsyncMock,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry)
        entry = await enqueue_calendar_sync(
            registry,
            task_id=task.id,
            action=SyncAction.DELETE,
            google_event_id="evt_abc",
        )

        assert entry.google_event_id == "evt_abc"
        assert entry.action == SyncAction.DELETE
        mock_process.assert_awaited_once()

    @patch("app.services.calendar._build_service")
    @patch("app.workers.tasks.get_worker_registry", new_callable=AsyncMock)
    async def test_kick_drains_queue_under_eager(
        self,
        mock_registry_fn: AsyncMock,
        mock_service_fn: MagicMock,
        registry: DatabaseRegistry,
    ) -> None:
        """enqueue_calendar_sync kicks process_sync_queue so CREATE completes."""
        mock_registry_fn.return_value = registry
        task = await create_task(registry)
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)

        mock_service = MagicMock()
        mock_service.events().insert().execute.return_value = {"id": "gcal_kick"}
        mock_service_fn.return_value = mock_service

        entry = await enqueue_calendar_sync(
            registry, task_id=task.id, action=SyncAction.CREATE
        )

        updated = await _reload_sync_item(registry, entry.id)
        assert updated is not None
        assert updated.status == SyncStatus.COMPLETED
        assert registry.tasks is not None
        refreshed = await registry.tasks.get(task.id)
        assert refreshed.google_event_id == "gcal_kick"


# --- retry_sync / process_sync_queue_now ---


class TestRetryAndProcessSyncNow:
    @patch("app.workers.tasks.process_sync_queue", new_callable=AsyncMock)
    async def test_retry_sync_kicks_drain(
        self,
        mock_process: AsyncMock,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry)
        item = await create_sync_queue_item(
            registry,
            task_id=task.id,
            status=SyncStatus.FAILED,
            attempts=3,
        )
        item.last_error = "No Google credentials"
        assert registry.tasks is not None
        await registry.tasks.update_sync(item)

        count = await TaskService(registry).retry_sync(task.id)

        assert count == 1
        mock_process.assert_awaited_once()
        updated = await _reload_sync_item(registry, item.id)
        assert updated is not None
        assert updated.status == SyncStatus.PENDING
        assert updated.attempts == 0

    @patch("app.services.calendar._build_service")
    @patch("app.workers.tasks.get_worker_registry", new_callable=AsyncMock)
    async def test_process_sync_queue_now_drains_pending(
        self,
        mock_registry_fn: AsyncMock,
        mock_service_fn: MagicMock,
        registry: DatabaseRegistry,
    ) -> None:
        mock_registry_fn.return_value = registry
        task = await create_task(registry)
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry,
            task_id=task.id,
            action=SyncAction.CREATE,
            status=SyncStatus.PENDING,
        )
        # Stuck future retry (pre-kick backlog).
        item.next_retry_at = datetime.now(UTC) + timedelta(hours=1)
        assert registry.tasks is not None
        await registry.tasks.update_sync(item)

        mock_service = MagicMock()
        mock_service.events().insert().execute.return_value = {"id": "gcal_now"}
        mock_service_fn.return_value = mock_service

        armed = await TaskService(registry).process_sync_queue_now()

        assert armed == 1
        updated = await _reload_sync_item(registry, item.id)
        assert updated is not None
        assert updated.status == SyncStatus.COMPLETED
        refreshed = await registry.tasks.get(task.id)
        assert refreshed.google_event_id == "gcal_now"


# --- sync_task_to_google ---


class TestSyncTaskToGoogle:
    @patch("app.services.calendar._build_service")
    async def test_create_sets_event_id(
        self, mock_service_fn: MagicMock, registry: DatabaseRegistry
    ) -> None:
        task = await create_task(registry)
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )

        mock_service = MagicMock()
        mock_service.events().insert().execute.return_value = {"id": "gcal_123"}
        mock_service_fn.return_value = mock_service

        await sync_task_to_google(registry, item)

        assert registry.tasks is not None
        updated = await registry.tasks.get(task.id)
        assert updated.google_event_id == "gcal_123"

    @patch("app.services.calendar._build_service")
    async def test_update_calls_api(
        self, mock_service_fn: MagicMock, registry: DatabaseRegistry
    ) -> None:
        task = await create_task(registry, google_event_id="gcal_existing")
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.UPDATE
        )

        mock_service = MagicMock()
        mock_service_fn.return_value = mock_service

        await sync_task_to_google(registry, item)

        mock_service.events().update.assert_called_once()

    @patch("app.services.calendar._build_service")
    async def test_delete_calls_api(
        self, mock_service_fn: MagicMock, registry: DatabaseRegistry
    ) -> None:
        task = await create_task(registry, google_event_id="gcal_to_delete")
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.DELETE
        )

        mock_service = MagicMock()
        mock_service_fn.return_value = mock_service

        await sync_task_to_google(registry, item)

        mock_service.events().delete.assert_called_once()

    async def test_skips_when_no_credentials(self, registry: DatabaseRegistry) -> None:
        task = await create_task(registry, telegram_user_id=999999)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )

        reason = await sync_task_to_google(registry, item)
        assert reason == "No Google credentials"
        assert registry.tasks is not None
        updated = await registry.tasks.get(task.id)
        assert updated.google_event_id is None

    async def test_skips_when_task_deleted(self, registry: DatabaseRegistry) -> None:
        task = await create_task(registry)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )
        assert registry.tasks is not None
        await registry.tasks.delete(task.id)

        reason = await sync_task_to_google(registry, item)
        assert reason == "Task not found"

    @patch("app.services.calendar._build_service")
    async def test_create_uses_deterministic_id_and_handles_409(
        self, mock_service_fn: MagicMock, registry: DatabaseRegistry
    ) -> None:
        from googleapiclient.errors import HttpError

        task = await create_task(registry)
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )

        resp = MagicMock()
        resp.status = 409
        mock_service = MagicMock()
        mock_service.events().insert().execute.side_effect = HttpError(
            resp=resp, content=b"conflict"
        )
        mock_service_fn.return_value = mock_service

        reason = await sync_task_to_google(registry, item)
        assert reason is None
        updated = await registry.tasks.get(task.id)
        assert updated.google_event_id == f"glorngtask{task.id}"

    @patch("app.services.calendar._build_service")
    async def test_delete_treats_404_and_410_as_success(
        self, mock_service_fn: MagicMock, registry: DatabaseRegistry
    ) -> None:
        from googleapiclient.errors import HttpError

        task = await create_task(registry, google_event_id="gcal_gone")
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.DELETE
        )

        for status in (404, 410):
            resp = MagicMock()
            resp.status = status
            mock_service = MagicMock()
            mock_service.events().delete().execute.side_effect = HttpError(
                resp=resp, content=b"gone"
            )
            mock_service_fn.return_value = mock_service

            reason = await sync_task_to_google(registry, item)
            assert reason is None

    async def test_reminder_minutes_capped_at_google_max(
        self, registry: DatabaseRegistry
    ) -> None:
        from app.services.calendar import (
            MAX_POPUP_REMINDER_MINUTES,
            _reminder_minutes_for_task,
        )
        from app.services.task import create_reminder

        scheduled = datetime.now(UTC) + timedelta(days=60)
        task = await create_task(registry, scheduled_at=scheduled)
        await create_reminder(
            registry,
            task_id=task.id,
            remind_at=scheduled - timedelta(minutes=MAX_POPUP_REMINDER_MINUTES + 60),
        )
        await create_reminder(
            registry,
            task_id=task.id,
            remind_at=scheduled - timedelta(minutes=30),
        )

        minutes = await _reminder_minutes_for_task(registry, task)
        assert minutes == [30]

    @patch("app.services.calendar._build_service")
    async def test_delete_absent_task_uses_allowed_user_id(
        self,
        mock_service_fn: MagicMock,
        registry: DatabaseRegistry,
    ) -> None:
        from types import SimpleNamespace

        allowed_uid = 777001
        await create_google_credential(registry, telegram_user_id=allowed_uid)
        task = await create_task(
            registry,
            telegram_user_id=allowed_uid,
            google_event_id="gcal_orphan",
        )
        item = await create_sync_queue_item(
            registry,
            task_id=task.id,
            action=SyncAction.DELETE,
            google_event_id="gcal_orphan",
        )
        assert registry.tasks is not None
        await registry.tasks.delete(task.id)

        mock_service = MagicMock()
        mock_service_fn.return_value = mock_service

        with patch(
            "app.services.calendar.get_settings",
            return_value=SimpleNamespace(TELEGRAM_ALLOWED_USER_ID=allowed_uid),
        ):
            reason = await sync_task_to_google(registry, item)

        assert reason is None
        mock_service.events().delete.assert_called_once()

    async def test_delete_absent_task_returns_not_found_when_allowed_user_unset(
        self,
        registry: DatabaseRegistry,
    ) -> None:
        from types import SimpleNamespace

        task = await create_task(registry, google_event_id="gcal_orphan_2")
        item = await create_sync_queue_item(
            registry,
            task_id=task.id,
            action=SyncAction.DELETE,
            google_event_id="gcal_orphan_2",
        )
        assert registry.tasks is not None
        await registry.tasks.delete(task.id)

        with patch(
            "app.services.calendar.get_settings",
            return_value=SimpleNamespace(TELEGRAM_ALLOWED_USER_ID=0),
        ):
            reason = await sync_task_to_google(registry, item)

        assert reason == "Task not found"

    async def test_build_service_caches_and_refreshes_on_expiry(
        self,
        registry: DatabaseRegistry,
    ) -> None:
        from types import SimpleNamespace

        from app.services.calendar import (
            GOOGLE_API_TIMEOUT_SECONDS,
            _build_service,
            _clear_service_cache,
        )

        cred = await create_google_credential(registry, telegram_user_id=777002)
        _clear_service_cache()

        mock_creds = MagicMock()
        mock_creds.valid = True
        mock_creds.expired = False
        mock_service = MagicMock()

        try:
            with (
                patch(
                    "app.services.calendar.get_settings",
                    return_value=SimpleNamespace(
                        GOOGLE_CLIENT_ID="cid",
                        GOOGLE_CLIENT_SECRET="csec",
                    ),
                ),
                patch(
                    "app.services.calendar.read_google_refresh_token",
                    return_value="rt",
                ),
                patch("app.services.calendar.Credentials", return_value=mock_creds),
                patch("app.services.calendar.httplib2.Http") as mock_http_cls,
                patch("app.services.calendar.google_auth_httplib2.AuthorizedHttp"),
                patch("app.services.calendar.build", return_value=mock_service) as bld,
            ):
                s1 = _build_service(cred)
                s2 = _build_service(cred)
                assert s1 is mock_service
                assert s2 is mock_service
                assert bld.call_count == 1
                assert mock_creds.refresh.call_count == 1
                mock_http_cls.assert_called_once_with(
                    timeout=GOOGLE_API_TIMEOUT_SECONDS
                )

                mock_creds.expired = True
                s3 = _build_service(cred)
                assert s3 is mock_service
                assert bld.call_count == 1
                assert mock_creds.refresh.call_count == 2
        finally:
            _clear_service_cache()


# --- process_sync_queue ---


class TestProcessSyncQueue:
    @patch("app.services.calendar._build_service")
    @patch(
        "app.workers.tasks.get_worker_registry",
        new_callable=AsyncMock,
    )
    async def test_processes_pending_items(
        self,
        mock_registry_fn: AsyncMock,
        mock_service_fn: MagicMock,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry)
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )

        mock_service = MagicMock()
        mock_service.events().insert().execute.return_value = {"id": "gcal_worker"}
        mock_service_fn.return_value = mock_service
        mock_registry_fn.return_value = registry

        await process_sync_queue()

        updated = await _reload_sync_item(registry, item.id)
        assert updated is not None
        assert updated.status == SyncStatus.COMPLETED

    @patch("app.services.calendar._build_service")
    @patch(
        "app.workers.tasks.get_worker_registry",
        new_callable=AsyncMock,
    )
    async def test_retries_on_failure(
        self,
        mock_registry_fn: AsyncMock,
        mock_service_fn: MagicMock,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry)
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )

        mock_service = MagicMock()
        mock_service.events().insert().execute.side_effect = RuntimeError("API down")
        mock_service_fn.return_value = mock_service
        mock_registry_fn.return_value = registry

        await process_sync_queue()

        updated = await _reload_sync_item(registry, item.id)
        assert updated is not None
        assert updated.status == SyncStatus.PENDING
        assert updated.attempts == 1
        assert "API down" in (updated.last_error or "")

    async def test_claim_next_pending_sync_prevents_double_claim(
        self,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )
        now = datetime.now(UTC)
        assert registry.tasks is not None

        first = await registry.tasks.claim_next_pending_sync(now=now, lease_seconds=120)
        second = await registry.tasks.claim_next_pending_sync(
            now=now, lease_seconds=120
        )

        assert first is not None
        assert first.id == item.id
        assert first.status == SyncStatus.IN_PROGRESS
        assert second is None

    @patch("app.services.calendar._build_service")
    @patch("app.workers.tasks.notify_admin", new_callable=AsyncMock)
    @patch(
        "app.workers.tasks.get_worker_registry",
        new_callable=AsyncMock,
    )
    async def test_marks_failed_after_max_attempts(
        self,
        mock_registry_fn: AsyncMock,
        mock_notify: AsyncMock,
        mock_service_fn: MagicMock,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry)
        await create_google_credential(registry, telegram_user_id=task.telegram_user_id)
        item = await create_sync_queue_item(
            registry,
            task_id=task.id,
            action=SyncAction.CREATE,
            attempts=4,
        )

        mock_service = MagicMock()
        mock_service.events().insert().execute.side_effect = RuntimeError(
            "still broken"
        )
        mock_service_fn.return_value = mock_service
        mock_registry_fn.return_value = registry

        await process_sync_queue()

        updated = await _reload_sync_item(registry, item.id)
        assert updated is not None
        assert updated.status == SyncStatus.FAILED
        assert updated.attempts == 5
        assert updated.error_notified is True
        mock_notify.assert_awaited_once()

    @patch(
        "app.workers.tasks.get_worker_registry",
        new_callable=AsyncMock,
    )
    async def test_marks_failed_when_no_credentials(
        self,
        mock_registry_fn: AsyncMock,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry, telegram_user_id=999999)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )

        mock_registry_fn.return_value = registry

        await process_sync_queue()

        updated = await _reload_sync_item(registry, item.id)
        assert updated is not None
        assert updated.status == SyncStatus.FAILED
        assert updated.last_error == "No Google credentials"

    @patch(
        "app.workers.tasks.get_worker_registry",
        new_callable=AsyncMock,
    )
    async def test_skips_future_retry_items(
        self,
        mock_registry_fn: AsyncMock,
        registry: DatabaseRegistry,
    ) -> None:
        task = await create_task(registry)
        item = await create_sync_queue_item(
            registry, task_id=task.id, action=SyncAction.CREATE
        )
        item.next_retry_at = datetime.now(UTC) + timedelta(hours=1)
        assert registry.tasks is not None
        await registry.tasks.update_sync(item)

        mock_registry_fn.return_value = registry

        await process_sync_queue()

        updated = await _reload_sync_item(registry, item.id)
        assert updated is not None
        assert updated.status == SyncStatus.PENDING


# --- OAuth callback ---


class TestGoogleOAuthCallback:
    @patch("app.routers.callbacks.Flow")
    @patch("app.routers.callbacks.notify_todobot_user", new_callable=AsyncMock)
    async def test_stores_credential(
        self,
        mock_notify: AsyncMock,
        mock_flow_cls: MagicMock,
        client: AsyncClient,
    ) -> None:
        from app.core.google_oauth_state import (
            generate_google_oauth_state,
            store_google_oauth_state,
        )

        state = generate_google_oauth_state()
        await store_google_oauth_state(state=state, telegram_user_id=123456)

        mock_creds = MagicMock()
        mock_creds.refresh_token = "new-refresh-token"

        mock_flow = MagicMock()
        mock_flow.credentials = mock_creds
        mock_flow_cls.from_client_config.return_value = mock_flow

        resp = await client.get(
            "/api/callbacks/google",
            params={"code": "auth-code", "state": state},
        )

        assert resp.status_code == 200
        assert "Connected" in resp.text
        mock_notify.assert_awaited_once_with(
            123456,
            "Google Calendar connected successfully!",
        )

    async def test_returns_400_on_oauth_error_param(self, client: AsyncClient) -> None:
        resp = await client.get(
            "/api/callbacks/google",
            params={"state": "some-state", "error": "access_denied"},
        )
        assert resp.status_code == 400
        assert "Error" in resp.text

    @patch("app.routers.callbacks.Flow")
    async def test_rejects_missing_refresh_token(
        self,
        mock_flow_cls: MagicMock,
        client: AsyncClient,
    ) -> None:
        from app.core.google_oauth_state import (
            generate_google_oauth_state,
            store_google_oauth_state,
        )

        state = generate_google_oauth_state()
        await store_google_oauth_state(state=state, telegram_user_id=123456)

        mock_creds = MagicMock()
        mock_creds.refresh_token = None

        mock_flow = MagicMock()
        mock_flow.credentials = mock_creds
        mock_flow_cls.from_client_config.return_value = mock_flow

        resp = await client.get(
            "/api/callbacks/google",
            params={"code": "auth-code", "state": state},
        )

        assert resp.status_code == 400

    async def test_rejects_invalid_state(self, client: AsyncClient) -> None:
        resp = await client.get(
            "/api/callbacks/google",
            params={"code": "auth-code", "state": "not-a-valid-state"},
        )

        assert resp.status_code == 400
