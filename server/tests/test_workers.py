"""Tests for Mongo-backed reminder claiming, scheduling, and asyncio scheduler."""

import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from app.db.registry import DatabaseRegistry
from app.services.task import create_reminder
from app.workers.job_names import JobName
from app.workers.scheduler import (
    DailyJobSpec,
    HourlyJobSpec,
    IntervalJobSpec,
    SchedulerState,
    poll_due_reminders,
    run_scheduler,
    run_scheduler_tick,
)
from app.workers.scheduling import schedule_reminder, supersede_unsent_reminders
from tests.factories import create_task


@pytest.mark.asyncio
async def test_schedule_reminder_returns_reminder_without_job_id(
    registry: DatabaseRegistry,
) -> None:
    task = await create_task(registry)
    remind_at = datetime.now(UTC) + timedelta(hours=1)
    reminder = await create_reminder(registry, task_id=task.id, remind_at=remind_at)

    result = await schedule_reminder(registry, reminder)

    assert result.id == reminder.id
    assert result.job_id is None


@pytest.mark.asyncio
async def test_schedule_reminder_skips_past_due(
    registry: DatabaseRegistry,
) -> None:
    task = await create_task(registry)
    remind_at = datetime.now(UTC) - timedelta(minutes=5)
    reminder = await create_reminder(registry, task_id=task.id, remind_at=remind_at)

    result = await schedule_reminder(registry, reminder)

    assert result.id == reminder.id
    assert result.job_id is None


@pytest.mark.asyncio
async def test_supersede_unsent_reminders_deletes_without_broker(
    registry: DatabaseRegistry,
) -> None:
    task = await create_task(registry)
    old_at = datetime.now(UTC) + timedelta(hours=2)
    new_at = datetime.now(UTC) + timedelta(hours=3)

    old = await create_reminder(
        registry, task_id=task.id, remind_at=old_at, job_id="job-old"
    )
    keep = await create_reminder(registry, task_id=task.id, remind_at=new_at)

    await supersede_unsent_reminders(registry, task.id, exclude_id=keep.id)

    assert registry.tasks is not None
    reminders = await registry.tasks.list_reminders_for_task(task.id)
    assert len(reminders) == 1
    assert await registry.tasks.get_reminder(keep.id) is not None
    assert await registry.tasks.get_reminder(old.id) is None


@pytest.mark.asyncio
async def test_claim_next_due_reminder_enforces_lease_and_retry(
    registry: DatabaseRegistry,
) -> None:
    assert registry.tasks is not None
    task = await create_task(registry)
    now = datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)
    due = await create_reminder(
        registry,
        task_id=task.id,
        remind_at=now - timedelta(seconds=10),
    )
    await create_reminder(
        registry,
        task_id=task.id,
        remind_at=now + timedelta(minutes=5),
    )
    sent = await create_reminder(
        registry,
        task_id=task.id,
        remind_at=now - timedelta(minutes=1),
    )
    await registry.tasks.update_reminder(sent.id, sent=True)

    # First claim succeeds; second claim before lease expires returns None.
    first, second = await asyncio.gather(
        registry.tasks.claim_next_due_reminder(now, lease_seconds=120),
        registry.tasks.claim_next_due_reminder(now, lease_seconds=120),
    )
    claims = [item for item in (first, second) if item is not None]
    assert len(claims) == 1
    assert claims[0].id == due.id

    # Still leased before expiry.
    before_expiry = now + timedelta(seconds=119)
    assert (
        await registry.tasks.claim_next_due_reminder(before_expiry, lease_seconds=120)
        is None
    )

    # Eligible again once lease expires while sent remains False.
    after_expiry = now + timedelta(seconds=120)
    retried = await registry.tasks.claim_next_due_reminder(
        after_expiry,
        lease_seconds=120,
    )
    assert retried is not None
    assert retried.id == due.id


@pytest.mark.asyncio
async def test_poll_due_reminders_invokes_send_reminder_and_isolates_errors(
    registry: DatabaseRegistry,
) -> None:
    task = await create_task(registry)
    now = datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)
    rem1 = await create_reminder(
        registry, task_id=task.id, remind_at=now - timedelta(seconds=30)
    )
    rem2 = await create_reminder(
        registry, task_id=task.id, remind_at=now - timedelta(seconds=10)
    )

    calls: list[int] = []

    async def fake_send(reminder_id: int) -> None:
        calls.append(reminder_id)
        if reminder_id == rem1.id:
            raise RuntimeError("telegram error")

    with patch("app.workers.scheduler.send_reminder", side_effect=fake_send):
        processed = await poll_due_reminders(now, registry=registry)

    assert processed == 2
    assert calls == [rem1.id, rem2.id]


@pytest.mark.asyncio
async def test_scheduler_tick_dispatches_all_jobs_on_schedule(
    registry: DatabaseRegistry,
) -> None:
    state = SchedulerState()
    calls: list[tuple[str, datetime]] = []

    def _recorder(name: str, clock_box: list[datetime], *, fail: bool = False):
        async def _fn() -> None:
            calls.append((name, clock_box[0]))
            if fail:
                raise RuntimeError(f"{name} boom")

        return _fn

    current = [datetime(2026, 6, 1, 3, 0, 0, tzinfo=UTC)]
    interval_jobs = (
        IntervalJobSpec(
            JobName.PROCESS_SYNC_QUEUE,
            30.0,
            _recorder(JobName.PROCESS_SYNC_QUEUE, current, fail=True),
        ),
        IntervalJobSpec(
            JobName.RUN_HEALTH_CHECKS,
            60.0,
            _recorder(JobName.RUN_HEALTH_CHECKS, current),
        ),
        IntervalJobSpec(
            JobName.CHECK_OVERDUE_TASKS,
            300.0,
            _recorder(JobName.CHECK_OVERDUE_TASKS, current),
        ),
    )
    hourly_jobs = (
        HourlyJobSpec(
            JobName.INGEST_NEWS,
            15,
            _recorder(JobName.INGEST_NEWS, current),
        ),
    )
    daily_jobs = (
        DailyJobSpec(
            JobName.CLEANUP_OLD_TASKS,
            3,
            0,
            _recorder(JobName.CLEANUP_OLD_TASKS, current),
        ),
        DailyJobSpec(
            JobName.CLEANUP_EXPIRED_SHARES,
            3,
            30,
            _recorder(JobName.CLEANUP_EXPIRED_SHARES, current),
        ),
        DailyJobSpec(
            JobName.CLEANUP_HEALTH_RESULTS,
            3,
            45,
            _recorder(JobName.CLEANUP_HEALTH_RESULTS, current),
        ),
    )

    with patch(
        "app.workers.scheduler.poll_due_reminders",
        new_callable=AsyncMock,
        return_value=0,
    ) as mock_poll:

        async def tick_at(dt: datetime) -> list[str]:
            current[0] = dt
            return await run_scheduler_tick(
                state,
                now=dt,
                registry=registry,
                interval_jobs=interval_jobs,
                hourly_jobs=hourly_jobs,
                daily_jobs=daily_jobs,
            )

        # 03:00:00 — initial tick fires reminders, interval jobs, and cleanup_old_tasks.
        ran = await tick_at(datetime(2026, 6, 1, 3, 0, 0, tzinfo=UTC))
        assert set(ran) == {
            JobName.SEND_REMINDER,
            JobName.PROCESS_SYNC_QUEUE,
            JobName.RUN_HEALTH_CHECKS,
            JobName.CHECK_OVERDUE_TASKS,
            JobName.CLEANUP_OLD_TASKS,
        }
        # 03:00:15 — reminders only (cleanup_old_tasks already fired for this day).
        assert await tick_at(datetime(2026, 6, 1, 3, 0, 15, tzinfo=UTC)) == [
            JobName.SEND_REMINDER
        ]
        # 03:00:30 — reminders + process_sync_queue.
        assert await tick_at(datetime(2026, 6, 1, 3, 0, 30, tzinfo=UTC)) == [
            JobName.SEND_REMINDER,
            JobName.PROCESS_SYNC_QUEUE,
        ]
        # 03:01:00 — reminders + process_sync_queue + run_health_checks.
        assert await tick_at(datetime(2026, 6, 1, 3, 1, 0, tzinfo=UTC)) == [
            JobName.SEND_REMINDER,
            JobName.PROCESS_SYNC_QUEUE,
            JobName.RUN_HEALTH_CHECKS,
        ]
        # 03:05:00 — includes check_overdue_tasks.
        ran_5m = await tick_at(datetime(2026, 6, 1, 3, 5, 0, tzinfo=UTC))
        assert JobName.CHECK_OVERDUE_TASKS in ran_5m
        # 03:15:00 & 03:15:30 — ingest_news fires once per hour slot.
        assert JobName.INGEST_NEWS in await tick_at(
            datetime(2026, 6, 1, 3, 15, 0, tzinfo=UTC)
        )
        assert JobName.INGEST_NEWS not in await tick_at(
            datetime(2026, 6, 1, 3, 15, 30, tzinfo=UTC)
        )
        # 03:30:00 — cleanup_expired_shares fires once.
        assert JobName.CLEANUP_EXPIRED_SHARES in await tick_at(
            datetime(2026, 6, 1, 3, 30, 0, tzinfo=UTC)
        )
        assert JobName.CLEANUP_EXPIRED_SHARES not in await tick_at(
            datetime(2026, 6, 1, 3, 30, 30, tzinfo=UTC)
        )
        # 03:45:00 — cleanup_health_results fires once.
        assert JobName.CLEANUP_HEALTH_RESULTS in await tick_at(
            datetime(2026, 6, 1, 3, 45, 0, tzinfo=UTC)
        )
        # 04:15:00 — ingest_news fires again in the next hour slot.
        assert JobName.INGEST_NEWS in await tick_at(
            datetime(2026, 6, 1, 4, 15, 0, tzinfo=UTC)
        )
        assert mock_poll.await_count == 11

    recorded_names = [name for name, _ in calls]
    assert recorded_names.count(JobName.INGEST_NEWS) == 2
    assert recorded_names.count(JobName.CLEANUP_OLD_TASKS) == 1
    assert recorded_names.count(JobName.CLEANUP_EXPIRED_SHARES) == 1
    assert recorded_names.count(JobName.CLEANUP_HEALTH_RESULTS) == 1


@pytest.mark.asyncio
async def test_run_scheduler_exits_cleanly_on_cancellation(
    registry: DatabaseRegistry,
) -> None:
    tick_started = asyncio.Event()
    now = datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)

    async def fake_sleep(_seconds: float) -> None:
        tick_started.set()
        await asyncio.sleep(60)

    with patch(
        "app.workers.scheduler.run_scheduler_tick",
        new_callable=AsyncMock,
        return_value=[],
    ) as mock_tick:
        task = asyncio.create_task(
            run_scheduler(
                tick_interval=15.0,
                clock=lambda: now,
                sleep=fake_sleep,
                registry=registry,
            )
        )
        await tick_started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    assert mock_tick.await_count == 1


@pytest.mark.asyncio
async def test_todobot_main_runs_scheduler_only_without_token(
    registry: DatabaseRegistry,
) -> None:
    from app.todobot import main as todobot_main

    fake_settings = SimpleNamespace(
        TELEGRAM_BOT_TO_DO_TOKEN="",
        REDIS_URL="redis://localhost:6379/0",
        REDIS_CACHE_URL="",
        sentry_enabled=lambda: False,
    )

    with (
        patch.object(todobot_main, "get_settings", return_value=fake_settings),
        patch.object(todobot_main, "init_redis", new_callable=AsyncMock) as mock_init,
        patch.object(todobot_main, "close_redis", new_callable=AsyncMock) as mock_close,
        patch.object(
            todobot_main,
            "get_worker_registry",
            new_callable=AsyncMock,
            return_value=registry,
        ),
        patch.object(
            todobot_main, "run_scheduler", new_callable=AsyncMock
        ) as mock_scheduler,
        patch.object(todobot_main, "Bot") as mock_bot,
    ):
        await todobot_main.main()

    mock_init.assert_awaited_once()
    mock_scheduler.assert_awaited_once_with(registry=registry)
    mock_bot.assert_not_called()
    mock_close.assert_awaited_once()


@pytest.mark.asyncio
async def test_run_health_checks_skips_when_untrusted_tools_disabled() -> None:
    from app.workers import tasks as worker_tasks

    fake_settings = SimpleNamespace(UNTRUSTED_URL_TOOLS_ENABLED=False)
    with (
        patch.object(worker_tasks, "get_settings", return_value=fake_settings),
        patch.object(
            worker_tasks, "get_worker_registry", new_callable=AsyncMock
        ) as mock_reg,
    ):
        await worker_tasks.run_health_checks()

    mock_reg.assert_not_awaited()
