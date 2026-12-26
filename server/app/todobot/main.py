"""Todobot entrypoint -- Telegram polling with embedded scheduler."""

import asyncio
from contextlib import suppress

import sentry_sdk
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.redis import DefaultKeyBuilder, RedisStorage
from aiogram.types import BotCommand

from app.core.logging import logger
from app.core.redis import close_redis, init_redis
from app.db.worker_registry import get_worker_registry
from app.settings import get_settings
from app.todobot.handlers import (
    calendar,
    oneshot,
    reminder,
    start,
    task_create,
    task_manage,
)
from app.todobot.middlewares.auth import AllowedUserMiddleware
from app.todobot.middlewares.db import MongoRegistryMiddleware
from app.workers.scheduler import run_scheduler


def _build_dispatcher(registry) -> Dispatcher:
    settings = get_settings()
    storage = RedisStorage.from_url(
        settings.REDIS_URL,
        key_builder=DefaultKeyBuilder(prefix="todobot_fsm"),
    )
    dp = Dispatcher(storage=storage)

    dp.message.middleware(MongoRegistryMiddleware(registry))
    dp.callback_query.middleware(MongoRegistryMiddleware(registry))

    dp.message.middleware(AllowedUserMiddleware())
    dp.callback_query.middleware(AllowedUserMiddleware())

    dp.include_router(start.router)
    dp.include_router(task_create.router)
    dp.include_router(task_manage.router)
    dp.include_router(reminder.router)
    dp.include_router(calendar.router)
    # Last: idle one-shot only after commands/menus/FSM handlers.
    dp.include_router(oneshot.router)

    return dp


def _init_todobot_sentry() -> None:
    """Initialize Sentry for the todobot process when enabled."""
    settings = get_settings()
    if not settings.sentry_enabled():
        return
    sentry_sdk.init(
        dsn=settings.SERVER_SENTRY_DSN,
        environment=settings.APP_ENV,
        release=settings.SERVER_SENTRY_RELEASE or None,
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_bodies": [],
        },
    )
    logger.info("Sentry initialized", context={"env": settings.APP_ENV})


async def main() -> None:
    _init_todobot_sentry()
    settings = get_settings()

    # OAuth/security Redis helpers need the app client (separate from FSM storage).
    await init_redis(settings.REDIS_URL, settings.REDIS_CACHE_URL or None)

    registry = await get_worker_registry()

    if not settings.TELEGRAM_BOT_TO_DO_TOKEN:
        logger.warning(
            "TELEGRAM_BOT_TO_DO_TOKEN is not set; running scheduler only "
            "(Telegram bot polling disabled)"
        )
        try:
            await run_scheduler(registry=registry)
        finally:
            await close_redis()
        return

    bot = Bot(token=settings.TELEGRAM_BOT_TO_DO_TOKEN)
    dp = _build_dispatcher(registry)

    logger.info(
        "Starting todobot",
        context={"allowed_user_id": settings.TELEGRAM_ALLOWED_USER_ID},
    )

    await bot.set_my_commands(
        [
            BotCommand(command="new", description="Quick-create a task"),
            BotCommand(command="tasks", description="View pending tasks"),
            BotCommand(command="month", description="Month busy-day grid"),
            BotCommand(command="connect_calendar", description="Link Google Calendar"),
            BotCommand(command="help", description="Show help & menu"),
        ]
    )

    scheduler_task = asyncio.create_task(
        run_scheduler(registry=registry), name="todobot-scheduler"
    )
    try:
        await dp.start_polling(bot)
    finally:
        scheduler_task.cancel()
        with suppress(asyncio.CancelledError):
            await scheduler_task
        await bot.session.close()
        await close_redis()


if __name__ == "__main__":
    asyncio.run(main())
