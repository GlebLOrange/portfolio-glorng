"""Tests for the in-process asyncio job queue."""

import asyncio

import pytest

from app.core.exceptions import ServiceUnavailableError
from app.workers.job_names import JobName
from app.workers.queue import (
    InProcessJobQueue,
    close_job_queue,
    get_job_queue,
    init_job_queue,
)


@pytest.mark.asyncio
async def test_enqueue_rejects_invalid_email() -> None:
    queue = InProcessJobQueue(handlers={})
    with pytest.raises(ServiceUnavailableError):
        await queue.enqueue(JobName.SEND_VERIFICATION_EMAIL, "", "token")


@pytest.mark.asyncio
async def test_enqueue_rejects_invalid_token() -> None:
    queue = InProcessJobQueue(handlers={})
    with pytest.raises(ServiceUnavailableError):
        await queue.enqueue(JobName.SEND_RESET_EMAIL, "user@glorng.dev", "   ")


@pytest.mark.asyncio
async def test_enqueue_rejects_invalid_reminder_id() -> None:
    queue = InProcessJobQueue(handlers={})
    with pytest.raises(ServiceUnavailableError):
        await queue.enqueue(JobName.SEND_REMINDER, 0)
    with pytest.raises(ServiceUnavailableError):
        await queue.enqueue(JobName.SEND_REMINDER, True)


@pytest.mark.asyncio
async def test_enqueue_rejects_process_sync_with_args() -> None:
    queue = InProcessJobQueue(handlers={})
    with pytest.raises(ServiceUnavailableError):
        await queue.enqueue(JobName.PROCESS_SYNC_QUEUE, 1)


@pytest.mark.asyncio
async def test_enqueue_rejects_send_reminder_on_in_process_queue() -> None:
    queue = InProcessJobQueue()
    with pytest.raises(ServiceUnavailableError):
        await queue.enqueue(JobName.SEND_REMINDER, 42)


@pytest.mark.asyncio
async def test_enqueue_dispatches_emails_without_blocking_and_drains() -> None:
    started = asyncio.Event()
    release = asyncio.Event()
    received: list[tuple[str, str, str]] = []

    async def fake_verify(email: str, token: str) -> None:
        started.set()
        await release.wait()
        received.append(("verify", email, token))

    async def fake_reset(email: str, token: str) -> None:
        received.append(("reset", email, token))

    queue = InProcessJobQueue(
        handlers={
            JobName.SEND_VERIFICATION_EMAIL: fake_verify,
            JobName.SEND_RESET_EMAIL: fake_reset,
        }
    )

    verify_id = await queue.enqueue(
        JobName.SEND_VERIFICATION_EMAIL,
        "  alice@glorng.dev  ",
        " verify-token ",
    )
    reset_id = await queue.enqueue(
        JobName.SEND_RESET_EMAIL,
        "  bob@glorng.dev  ",
        " reset-token ",
    )

    assert verify_id
    assert reset_id
    await started.wait()
    # Verification handler is still waiting, proving enqueue returned non-blocking.
    assert ("verify", "alice@glorng.dev", "verify-token") not in received

    release.set()
    await queue.drain(timeout=2.0)

    assert ("verify", "alice@glorng.dev", "verify-token") in received
    assert ("reset", "bob@glorng.dev", "reset-token") in received


@pytest.mark.asyncio
async def test_enqueue_process_sync_queue_runs_in_process() -> None:
    done = asyncio.Event()

    async def fake_sync() -> None:
        done.set()

    queue = InProcessJobQueue(handlers={JobName.PROCESS_SYNC_QUEUE: fake_sync})

    job_id = await queue.enqueue(JobName.PROCESS_SYNC_QUEUE)
    await queue.drain(timeout=2.0)

    assert job_id
    assert done.is_set()


@pytest.mark.asyncio
async def test_enqueue_isolates_handler_errors() -> None:
    async def failing_reset(email: str, token: str) -> None:
        raise RuntimeError("smtp down")

    queue = InProcessJobQueue(handlers={JobName.SEND_RESET_EMAIL: failing_reset})

    await queue.enqueue(JobName.SEND_RESET_EMAIL, "user@glorng.dev", "tok-1")
    await queue.drain(timeout=2.0)


@pytest.mark.asyncio
async def test_revoke_cancels_pending_task() -> None:
    started = asyncio.Event()
    cancelled = asyncio.Event()

    async def slow_handler(email: str, token: str) -> None:
        started.set()
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            cancelled.set()
            raise

    queue = InProcessJobQueue(handlers={JobName.SEND_VERIFICATION_EMAIL: slow_handler})
    job_id = await queue.enqueue(
        JobName.SEND_VERIFICATION_EMAIL,
        "user@glorng.dev",
        "tok-2",
    )
    await started.wait()
    await queue.revoke(job_id)
    await queue.drain(timeout=2.0)

    assert cancelled.is_set()


@pytest.mark.asyncio
async def test_close_job_queue_drains_tracked_tasks() -> None:
    await close_job_queue()
    try:
        init_job_queue()
        queue = get_job_queue()
        assert isinstance(queue, InProcessJobQueue)
        completed = asyncio.Event()

        async def fast_verify(email: str, token: str) -> None:
            await asyncio.sleep(0)
            completed.set()

        queue._handlers[JobName.SEND_VERIFICATION_EMAIL] = fast_verify
        await queue.enqueue(
            JobName.SEND_VERIFICATION_EMAIL,
            "user@glorng.dev",
            "tok-3",
        )
        await close_job_queue(timeout=2.0)
        assert completed.is_set()
    finally:
        # Restore shared queue for subsequent tests relying on conftest setup.
        init_job_queue()
