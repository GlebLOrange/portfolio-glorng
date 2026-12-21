"""In-process asyncio job queue for fire-and-forget background work."""

import asyncio
from collections.abc import Callable, Coroutine
from datetime import datetime
from typing import Any, Protocol
from uuid import uuid4

from app.core.exceptions import ServiceUnavailableError
from app.core.logging import logger
from app.workers.job_names import JobName
from app.workers.tasks import (
    process_sync_queue,
    send_reset_email,
    send_verification_email,
)

_MAX_EMAIL_LEN = 254
_MAX_TOKEN_LEN = 512
_DEFAULT_DRAIN_TIMEOUT_SECONDS = 10.0

type _JobHandler = Callable[..., Coroutine[Any, Any, None]]


class JobQueue(Protocol):
    async def enqueue(
        self,
        job: JobName,
        *args: object,
        eta: datetime | None = None,
    ) -> str: ...

    async def revoke(self, task_id: str) -> None: ...


def _sanitize_enqueue_args(job: JobName, args: tuple[object, ...]) -> tuple[Any, ...]:
    if job in {JobName.SEND_VERIFICATION_EMAIL, JobName.SEND_RESET_EMAIL}:
        if len(args) != 2:
            msg = f"{job} requires email and token"
            raise ValueError(msg)
        email = str(args[0]).strip()
        token = str(args[1]).strip()
        if not email or len(email) > _MAX_EMAIL_LEN:
            msg = "Invalid email for background job"
            raise ValueError(msg)
        if not token or len(token) > _MAX_TOKEN_LEN:
            msg = "Invalid token for background job"
            raise ValueError(msg)
        return (email, token)

    if job == JobName.SEND_REMINDER:
        if len(args) != 1:
            msg = "send_reminder requires reminder_id"
            raise ValueError(msg)
        reminder_id = args[0]
        if not isinstance(reminder_id, int) or isinstance(reminder_id, bool):
            msg = "reminder_id must be a positive integer"
            raise ValueError(msg)
        if reminder_id <= 0:
            msg = "reminder_id must be a positive integer"
            raise ValueError(msg)
        return (reminder_id,)

    if job == JobName.PROCESS_SYNC_QUEUE:
        if args:
            msg = "process_sync_queue takes no arguments"
            raise ValueError(msg)
        return ()

    msg = f"Unsupported on-demand job: {job}"
    raise ValueError(msg)


class InProcessJobQueue:
    """Run supported background jobs as tracked in-process asyncio tasks."""

    def __init__(
        self,
        handlers: dict[JobName, _JobHandler] | None = None,
    ) -> None:
        self._handlers: dict[JobName, _JobHandler] = handlers or {
            JobName.SEND_VERIFICATION_EMAIL: send_verification_email,
            JobName.SEND_RESET_EMAIL: send_reset_email,
            JobName.PROCESS_SYNC_QUEUE: process_sync_queue,
        }
        self._tasks: dict[str, asyncio.Task[None]] = {}

    async def enqueue(
        self,
        job: JobName,
        *args: object,
        eta: datetime | None = None,
    ) -> str:
        del eta  # Reminders are polled from MongoDB; queued jobs run immediately.
        try:
            sanitized = _sanitize_enqueue_args(job, args)
            handler = self._handlers[job]
        except (KeyError, ValueError) as exc:
            logger.error(
                "Rejected background job enqueue",
                error=exc,
                context={"job": job},
            )
            raise ServiceUnavailableError(
                "Unable to queue background job",
            ) from exc

        job_id = uuid4().hex

        async def _runner() -> None:
            try:
                await handler(*sanitized)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.error(
                    "In-process background job failed",
                    error=exc,
                    context={"job": job, "job_id": job_id},
                )

        task = asyncio.create_task(_runner(), name=f"job:{job}:{job_id[:8]}")
        self._tasks[job_id] = task
        task.add_done_callback(lambda _task, jid=job_id: self._tasks.pop(jid, None))
        return job_id

    async def revoke(self, task_id: str) -> None:
        clean_id = task_id.strip()
        if not clean_id:
            return
        task = self._tasks.get(clean_id)
        if task is not None and not task.done():
            task.cancel()

    async def drain(self, timeout: float = _DEFAULT_DRAIN_TIMEOUT_SECONDS) -> None:
        """Await tracked tasks up to ``timeout`` seconds, cancelling stragglers."""
        pending = [task for task in self._tasks.values() if not task.done()]
        if not pending:
            return
        _done, unfinished = await asyncio.wait(pending, timeout=timeout)
        if not unfinished:
            return
        logger.warning(
            "Cancelling unfinished in-process jobs on shutdown",
            context={"count": len(unfinished), "timeout": timeout},
        )
        for task in unfinished:
            task.cancel()
        await asyncio.gather(*unfinished, return_exceptions=True)


_queue: JobQueue | None = None


def init_job_queue() -> None:
    """Create the shared job queue (idempotent)."""
    global _queue
    if _queue is not None:
        return
    _queue = InProcessJobQueue()
    logger.info("Job queue initialized")


async def close_job_queue(
    *,
    timeout: float = _DEFAULT_DRAIN_TIMEOUT_SECONDS,
) -> None:
    """Drain pending tasks and release the shared job queue."""
    global _queue
    queue = _queue
    _queue = None
    if isinstance(queue, InProcessJobQueue):
        await queue.drain(timeout=timeout)
    logger.info("Job queue closed")


def get_job_queue() -> JobQueue:
    """Return the shared queue; raises if not initialized."""
    if _queue is None:
        raise RuntimeError("Job queue not initialized. Call init_job_queue() first.")
    return _queue
