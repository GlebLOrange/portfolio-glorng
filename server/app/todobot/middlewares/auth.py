"""Reject updates from non-allowed Telegram users."""

from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.core.logging import logger
from app.settings import get_settings


class AllowedUserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message | CallbackQuery):
            allowed_id = get_settings().TELEGRAM_ALLOWED_USER_ID
            user = event.from_user
            if not allowed_id or user is None or user.id != allowed_id:
                logger.warning(
                    "Unauthorized Telegram update",
                    context={"user_id": user.id if user else None},
                )
                if isinstance(event, CallbackQuery):
                    with suppress(Exception):
                        await event.answer("Unauthorized.", show_alert=True)
                return None
        return await handler(event, data)
