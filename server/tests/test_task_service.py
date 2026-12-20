from datetime import UTC, datetime, timedelta

import pytest

from app.core.exceptions import ConflictError, ValidationError
from app.db.documents.task import TaskStatus
from app.db.registry import DatabaseRegistry
from app.services.task import TaskService
from tests.factories import create_task


@pytest.mark.asyncio
async def test_create_task_sanitizes_via_task_text_fields(
    registry: DatabaseRegistry,
) -> None:
    svc = TaskService(registry)
    task = await svc.create_task(
        telegram_user_id=123456789,
        title="  buy\x00 milk  ",
        scheduled_at=datetime(2026, 6, 1, 10, 0, tzinfo=UTC),
        description="  notes\x00  ",
        location="  home  ",
    )

    assert task.title == "buy milk"
    assert task.description == "notes"
    assert task.location == "home"


@pytest.mark.asyncio
async def test_create_task_rejects_blank_title(registry: DatabaseRegistry) -> None:
    svc = TaskService(registry)
    with pytest.raises(ValidationError, match="Title must not be empty"):
        await svc.create_task(
            telegram_user_id=123456789,
            title="   \x00  ",
            scheduled_at=datetime(2026, 6, 1, 10, 0, tzinfo=UTC),
        )


@pytest.mark.asyncio
async def test_change_status_rejects_complete_for_future_task(
    registry: DatabaseRegistry,
) -> None:
    """Future tasks cannot be marked completed."""
    svc = TaskService(registry)
    task = await create_task(
        registry,
        telegram_user_id=123456789,
        title="Later",
        scheduled_at=datetime.now(UTC) + timedelta(days=2),
    )
    with pytest.raises(ConflictError, match="future"):
        await svc.change_status(task_id=task.id, new_status=TaskStatus.COMPLETED)


@pytest.mark.asyncio
async def test_get_closest_pending_tasks_merges_by_distance(
    registry: DatabaseRegistry,
) -> None:
    """Closest pending prefers nearer overdue and upcoming."""
    svc = TaskService(registry)
    now = datetime.now(UTC)
    near_future = await create_task(
        registry,
        telegram_user_id=42,
        title="Soon",
        scheduled_at=now + timedelta(hours=1),
    )
    await create_task(
        registry,
        telegram_user_id=42,
        title="Far",
        scheduled_at=now + timedelta(days=10),
    )
    near_past = await create_task(
        registry,
        telegram_user_id=42,
        title="Overdue",
        scheduled_at=now - timedelta(hours=2),
    )
    closest = await svc.get_closest_pending_tasks(telegram_user_id=42, limit=2)
    ids = {task.id for task in closest}
    assert near_future.id in ids
    assert near_past.id in ids
    assert len(closest) == 2


@pytest.mark.asyncio
async def test_update_task_status_skips_sync_enqueue_for_cancelled_and_not_completed(
    registry: DatabaseRegistry,
) -> None:
    from unittest.mock import AsyncMock, patch

    svc = TaskService(registry)
    task = await create_task(
        registry,
        telegram_user_id=42,
        title="Synced task",
        google_event_id="gcal_skip_1",
    )
    with patch.object(
        svc,
        "enqueue_calendar_sync",
        new_callable=AsyncMock,
    ) as mock_enqueue:
        await svc.update_task_status(task=task, new_status=TaskStatus.CANCELLED)
        await svc.update_task_status(task=task, new_status=TaskStatus.NOT_COMPLETED)
        mock_enqueue.assert_not_awaited()

        await svc.update_task_status(task=task, new_status=TaskStatus.COMPLETED)
        mock_enqueue.assert_awaited_once()


@pytest.mark.asyncio
async def test_delete_old_tasks_removes_related_docs(
    registry: DatabaseRegistry,
) -> None:
    from app.db.documents.task import SyncAction
    from tests.factories import create_sync_queue_item

    svc = TaskService(registry)
    old_at = datetime.now(UTC) - timedelta(days=200)
    task = await create_task(registry, telegram_user_id=42, scheduled_at=old_at)
    assert registry.tasks is not None
    await registry.tasks.create_reminder(
        task_id=task.id,
        remind_at=old_at - timedelta(minutes=30),
    )
    await registry.tasks.add_status_history(
        task_id=task.id,
        old_status=TaskStatus.PENDING.value,
        new_status=TaskStatus.COMPLETED.value,
    )
    await create_sync_queue_item(registry, task_id=task.id, action=SyncAction.CREATE)

    deleted = await svc.delete_old_tasks(months=4)
    assert deleted == 1
    assert await registry.tasks.get_or_none(task.id) is None
    assert await registry.tasks.list_reminders_for_task(task.id) == []
    assert await registry.tasks.list_status_history(task.id) == []
    assert (
        await registry.mongo_db.google_sync_queue.count_documents({"task_id": task.id})
        == 0
    )
