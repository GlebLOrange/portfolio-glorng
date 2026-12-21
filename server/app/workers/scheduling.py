"""Reminder persistence helpers for the Mongo-polled scheduler."""

from datetime import UTC, datetime

from app.core.logging import logger
from app.core.utils import as_utc
from app.db.documents.task import Reminder
from app.db.registry import DatabaseRegistry


async def supersede_unsent_reminders(
    registry: DatabaseRegistry,
    task_id: int,
    *,
    exclude_id: int | None = None,
) -> None:
    """Delete unsent future reminders for a task."""
    if registry.tasks is None:
        msg = "Tasks repository is not initialized"
        raise RuntimeError(msg)

    now = datetime.now(UTC)
    reminders = await registry.tasks.delete_unsent_reminders(
        task_id,
        now=now,
        exclude_id=exclude_id,
    )
    if not reminders:
        return

    logger.info(
        "Superseded unsent reminders",
        context={"task_id": task_id, "count": len(reminders)},
    )


async def schedule_reminder(
    registry: DatabaseRegistry,
    reminder: Reminder,
) -> Reminder:
    """Acknowledge a persisted reminder for the Mongo-polled scheduler."""
    if registry.tasks is None:
        msg = "Tasks repository is not initialized"
        raise RuntimeError(msg)

    now = datetime.now(UTC)
    remind_at = as_utc(reminder.remind_at)
    if reminder.sent or remind_at <= now:
        return reminder

    logger.info(
        "Reminder scheduled",
        context={"reminder_id": reminder.id, "remind_at": remind_at.isoformat()},
    )
    return reminder
