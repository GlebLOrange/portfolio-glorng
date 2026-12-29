"""Smoke test for old-tasks cleanup worker."""

from unittest.mock import AsyncMock, patch

import pytest

from app.db.registry import DatabaseRegistry
from app.workers.tasks import cleanup_old_tasks


@pytest.mark.asyncio
async def test_cleanup_old_tasks_worker_invokes_service(
    registry: DatabaseRegistry,
) -> None:
    mock_cleanup = AsyncMock(return_value=3)

    with (
        patch(
            "app.workers.tasks.get_worker_registry",
            new_callable=AsyncMock,
            return_value=registry,
        ),
        patch("app.workers.tasks.delete_old_tasks", mock_cleanup),
    ):
        await cleanup_old_tasks()

    mock_cleanup.assert_awaited_once_with(registry, months=4)
