"""Mongo-polled asyncio scheduler embedded in the todobot process."""

import asyncio
from collections.abc import Awaitable, Callable, Coroutine
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any

from app.core.logging import logger
from app.core.utils import as_utc
from app.db.registry import DatabaseRegistry
from app.db.worker_registry import get_worker_registry
from app.workers.job_names import JobName
from app.workers.tasks import (
    check_overdue_tasks,
    cleanup_expired_shares,
    cleanup_health_results,
    cleanup_old_tasks,
    ingest_news,
    process_sync_queue,
    run_health_checks,
    send_reminder,
)

TICK_INTERVAL_SECONDS = 15.0
REMINDER_INTERVAL_SECONDS = 15.0
REMINDER_LEASE_SECONDS = 120
REMINDER_BATCH_LIMIT = 20
SYNC_QUEUE_INTERVAL_SECONDS = 30.0
HEALTH_CHECKS_INTERVAL_SECONDS = 60.0
OVERDUE_TASKS_INTERVAL_SECONDS = 300.0

NEWS_INGEST_MINUTE = 15
CLEANUP_OLD_TASKS_HOUR = 3
CLEANUP_OLD_TASKS_MINUTE = 0
CLEANUP_EXPIRED_SHARES_HOUR = 3
CLEANUP_EXPIRED_SHARES_MINUTE = 30
CLEANUP_HEALTH_RESULTS_HOUR = 3
CLEANUP_HEALTH_RESULTS_MINUTE = 45

type _JobCoroutine = Callable[[], Coroutine[Any, Any, None]]


@dataclass(frozen=True)
class IntervalJobSpec:
    name: str
    interval_seconds: float
    coro_fn: _JobCoroutine


@dataclass(frozen=True)
class HourlyJobSpec:
    name: str
    minute: int
    coro_fn: _JobCoroutine


@dataclass(frozen=True)
class DailyJobSpec:
    name: str
    hour: int
    minute: int
    coro_fn: _JobCoroutine


@dataclass
class SchedulerState:
    """Tracks last execution time/slot for interval, hourly, and daily jobs."""

    last_interval_run: dict[str, datetime] = field(default_factory=dict)
    last_hourly_slot: dict[str, tuple[int, int, int, int]] = field(default_factory=dict)
    last_daily_slot: dict[str, date] = field(default_factory=dict)


async def poll_due_reminders(
    now: datetime,
    *,
    registry: DatabaseRegistry | None = None,
    lease_seconds: int = REMINDER_LEASE_SECONDS,
    max_batch: int = REMINDER_BATCH_LIMIT,
) -> int:
    """Claim and send due reminders up to ``max_batch`` per tick."""
    db_registry = registry if registry is not None else await get_worker_registry()
    if db_registry.tasks is None:
        return 0

    now_utc = as_utc(now)
    processed = 0
    for _ in range(max_batch):
        rem = await db_registry.tasks.claim_next_due_reminder(
            now_utc,
            lease_seconds=lease_seconds,
        )
        if rem is None:
            break
        processed += 1
        try:
            await send_reminder(rem.id)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error(
                "Scheduled reminder failed",
                error=exc,
                context={"reminder_id": rem.id, "task_id": rem.task_id},
            )
    return processed


def _default_interval_jobs() -> tuple[IntervalJobSpec, ...]:
    return (
        IntervalJobSpec(
            name=JobName.PROCESS_SYNC_QUEUE,
            interval_seconds=SYNC_QUEUE_INTERVAL_SECONDS,
            coro_fn=process_sync_queue,
        ),
        IntervalJobSpec(
            name=JobName.RUN_HEALTH_CHECKS,
            interval_seconds=HEALTH_CHECKS_INTERVAL_SECONDS,
            coro_fn=run_health_checks,
        ),
        IntervalJobSpec(
            name=JobName.CHECK_OVERDUE_TASKS,
            interval_seconds=OVERDUE_TASKS_INTERVAL_SECONDS,
            coro_fn=check_overdue_tasks,
        ),
    )


def _default_hourly_jobs() -> tuple[HourlyJobSpec, ...]:
    return (
        HourlyJobSpec(
            name=JobName.INGEST_NEWS,
            minute=NEWS_INGEST_MINUTE,
            coro_fn=ingest_news,
        ),
    )


def _default_daily_jobs() -> tuple[DailyJobSpec, ...]:
    return (
        DailyJobSpec(
            name=JobName.CLEANUP_OLD_TASKS,
            hour=CLEANUP_OLD_TASKS_HOUR,
            minute=CLEANUP_OLD_TASKS_MINUTE,
            coro_fn=cleanup_old_tasks,
        ),
        DailyJobSpec(
            name=JobName.CLEANUP_EXPIRED_SHARES,
            hour=CLEANUP_EXPIRED_SHARES_HOUR,
            minute=CLEANUP_EXPIRED_SHARES_MINUTE,
            coro_fn=cleanup_expired_shares,
        ),
        DailyJobSpec(
            name=JobName.CLEANUP_HEALTH_RESULTS,
            hour=CLEANUP_HEALTH_RESULTS_HOUR,
            minute=CLEANUP_HEALTH_RESULTS_MINUTE,
            coro_fn=cleanup_health_results,
        ),
    )


async def _run_isolated(name: str, coro_fn: _JobCoroutine) -> None:
    try:
        await coro_fn()
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.error(
            "Scheduled job failed",
            error=exc,
            context={"job": name},
        )


def _is_interval_due(
    state: SchedulerState,
    name: str,
    interval_seconds: float,
    now_utc: datetime,
) -> bool:
    last_run = state.last_interval_run.get(name)
    return last_run is None or (now_utc - last_run).total_seconds() >= interval_seconds


async def run_scheduler_tick(
    state: SchedulerState,
    now: datetime | None = None,
    *,
    registry: DatabaseRegistry | None = None,
    interval_jobs: tuple[IntervalJobSpec, ...] | None = None,
    hourly_jobs: tuple[HourlyJobSpec, ...] | None = None,
    daily_jobs: tuple[DailyJobSpec, ...] | None = None,
) -> list[str]:
    """Evaluate and execute all jobs due at ``now``, returning dispatched names."""
    now_utc = as_utc(now if now is not None else datetime.now(UTC))
    executed: list[str] = []

    if _is_interval_due(
        state,
        JobName.SEND_REMINDER,
        REMINDER_INTERVAL_SECONDS,
        now_utc,
    ):
        state.last_interval_run[JobName.SEND_REMINDER] = now_utc
        await _run_isolated(
            JobName.SEND_REMINDER,
            lambda: _poll_reminders_coro(now_utc, registry=registry),
        )
        executed.append(JobName.SEND_REMINDER)

    for interval_job in (
        interval_jobs if interval_jobs is not None else _default_interval_jobs()
    ):
        if _is_interval_due(
            state,
            interval_job.name,
            interval_job.interval_seconds,
            now_utc,
        ):
            state.last_interval_run[interval_job.name] = now_utc
            await _run_isolated(interval_job.name, interval_job.coro_fn)
            executed.append(interval_job.name)

    hour_slot = (now_utc.year, now_utc.month, now_utc.day, now_utc.hour)
    active_hourly = hourly_jobs if hourly_jobs is not None else _default_hourly_jobs()
    for hourly_job in active_hourly:
        if (
            now_utc.minute == hourly_job.minute
            and state.last_hourly_slot.get(hourly_job.name) != hour_slot
        ):
            state.last_hourly_slot[hourly_job.name] = hour_slot
            await _run_isolated(hourly_job.name, hourly_job.coro_fn)
            executed.append(hourly_job.name)

    day_slot = now_utc.date()
    for daily_job in daily_jobs if daily_jobs is not None else _default_daily_jobs():
        if (
            now_utc.hour == daily_job.hour
            and now_utc.minute == daily_job.minute
            and state.last_daily_slot.get(daily_job.name) != day_slot
        ):
            state.last_daily_slot[daily_job.name] = day_slot
            await _run_isolated(daily_job.name, daily_job.coro_fn)
            executed.append(daily_job.name)

    return executed


async def _poll_reminders_coro(
    now_utc: datetime,
    *,
    registry: DatabaseRegistry | None = None,
) -> None:
    await poll_due_reminders(now_utc, registry=registry)


async def run_scheduler(
    *,
    tick_interval: float = TICK_INTERVAL_SECONDS,
    clock: Callable[[], datetime] | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    stop_event: asyncio.Event | None = None,
    registry: DatabaseRegistry | None = None,
) -> None:
    """Continuously run scheduled jobs until cancelled or ``stop_event`` is set."""
    state = SchedulerState()
    now_fn = clock if clock is not None else lambda: datetime.now(UTC)
    logger.info("Scheduler started", context={"tick_interval": tick_interval})
    try:
        while stop_event is None or not stop_event.is_set():
            await run_scheduler_tick(state, now=now_fn(), registry=registry)
            if stop_event is not None and stop_event.is_set():
                break
            await sleep(tick_interval)
    finally:
        logger.info("Scheduler stopped")
