"""Regression tests for todobot auth middleware, callback user IDs, and Markdown."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.db.registry import DatabaseRegistry
from app.services.task import create_reminder
from app.todobot.handlers import calendar as calendar_handler
from app.todobot.handlers import oneshot as oneshot_handler
from app.todobot.handlers import start as start_handler
from app.todobot.handlers import task_manage as task_manage_handler
from app.todobot.middlewares.auth import AllowedUserMiddleware
from app.todobot.utils.oneshot import ParsedTask
from app.workers.tasks import send_reminder
from tests.factories import create_google_credential, create_task


class TestAllowedUserMiddleware:
    async def test_rejects_unauthorized_message(self, monkeypatch) -> None:
        from aiogram.types import Message

        monkeypatch.setattr(
            "app.todobot.middlewares.auth.get_settings",
            lambda: SimpleNamespace(TELEGRAM_ALLOWED_USER_ID=42),
        )
        mw = AllowedUserMiddleware()
        handler = AsyncMock()
        event = MagicMock(spec=Message)
        event.from_user = SimpleNamespace(id=99)

        result = await mw(handler, event, {})
        assert result is None
        handler.assert_not_awaited()

    async def test_rejects_unauthorized_callback_query(self, monkeypatch) -> None:
        from aiogram.types import CallbackQuery

        monkeypatch.setattr(
            "app.todobot.middlewares.auth.get_settings",
            lambda: SimpleNamespace(TELEGRAM_ALLOWED_USER_ID=42),
        )
        mw = AllowedUserMiddleware()
        handler = AsyncMock()
        event = MagicMock(spec=CallbackQuery)
        event.from_user = SimpleNamespace(id=99)
        event.answer = AsyncMock()

        result = await mw(handler, event, {})
        assert result is None
        handler.assert_not_awaited()
        event.answer.assert_awaited_once()

    async def test_fails_closed_when_allowed_user_id_zero(self, monkeypatch) -> None:
        from aiogram.types import Message

        monkeypatch.setattr(
            "app.todobot.middlewares.auth.get_settings",
            lambda: SimpleNamespace(TELEGRAM_ALLOWED_USER_ID=0),
        )
        mw = AllowedUserMiddleware()
        handler = AsyncMock()
        event = MagicMock(spec=Message)
        event.from_user = SimpleNamespace(id=42)

        result = await mw(handler, event, {})
        assert result is None
        handler.assert_not_awaited()

    async def test_fails_closed_when_from_user_missing(self, monkeypatch) -> None:
        from aiogram.types import Message

        monkeypatch.setattr(
            "app.todobot.middlewares.auth.get_settings",
            lambda: SimpleNamespace(TELEGRAM_ALLOWED_USER_ID=42),
        )
        mw = AllowedUserMiddleware()
        handler = AsyncMock()
        event = MagicMock(spec=Message)
        event.from_user = None

        result = await mw(handler, event, {})
        assert result is None
        handler.assert_not_awaited()

    async def test_allows_matching_user_on_callback_query(self, monkeypatch) -> None:
        from aiogram.types import CallbackQuery

        monkeypatch.setattr(
            "app.todobot.middlewares.auth.get_settings",
            lambda: SimpleNamespace(TELEGRAM_ALLOWED_USER_ID=42),
        )
        mw = AllowedUserMiddleware()
        handler = AsyncMock(return_value="ok")
        event = MagicMock(spec=CallbackQuery)
        event.from_user = SimpleNamespace(id=42)

        result = await mw(handler, event, {})
        assert result == "ok"
        handler.assert_awaited_once()


class TestCallbackUsesHumanUserId:
    async def test_cal_hub_and_month_forward_callback_user_id(
        self, registry: DatabaseRegistry
    ) -> None:
        cb = MagicMock()
        cb.data = "cal:hub"
        cb.from_user = SimpleNamespace(id=777)
        cb.message = MagicMock()
        cb.message.from_user = SimpleNamespace(id=111)  # bot ID
        cb.answer = AsyncMock()

        with patch.object(
            calendar_handler,
            "send_calendar_hub",
            new_callable=AsyncMock,
        ) as mock_hub:
            await calendar_handler.handle_calendar_callbacks(cb, registry)
            assert mock_hub.call_args.kwargs["telegram_user_id"] == 777

        cb.data = "cal:month"
        with patch.object(
            calendar_handler,
            "send_month_view",
            new_callable=AsyncMock,
        ) as mock_month:
            await calendar_handler.handle_calendar_callbacks(cb, registry)
            assert mock_month.call_args.kwargs["telegram_user_id"] == 777

    async def test_oneshot_date_pick_saves_under_callback_user_id(
        self, registry: DatabaseRegistry
    ) -> None:
        cb = MagicMock()
        cb.data = "date:2026-12-25"
        cb.from_user = SimpleNamespace(id=777)
        cb.message = MagicMock()
        cb.message.from_user = SimpleNamespace(id=111)  # bot ID
        cb.message.answer = AsyncMock()
        cb.answer = AsyncMock()

        state = MagicMock()
        state.get_data = AsyncMock(return_value={})
        state.clear = AsyncMock()

        complete = ParsedTask(
            title="Buy gift",
            date=datetime(2026, 12, 25).date(),
            time=datetime(2026, 12, 25, 10, 0).time(),
        )
        with (
            patch.object(oneshot_handler, "parsed_from_fsm", return_value=complete),
            patch.object(oneshot_handler, "merge_clarification", return_value=complete),
            patch.object(
                oneshot_handler,
                "_save_oneshot",
                new_callable=AsyncMock,
            ) as mock_save,
        ):
            await oneshot_handler.oneshot_date_pick(cb, state, registry)
            assert mock_save.call_args.kwargs["telegram_user_id"] == 777

    async def test_welcome_callbacks_forward_callback_user_id(
        self, registry: DatabaseRegistry
    ) -> None:
        cb = MagicMock()
        cb.from_user = SimpleNamespace(id=777)
        cb.message = MagicMock()
        cb.message.from_user = SimpleNamespace(id=111)  # bot ID
        cb.answer = AsyncMock()

        state = MagicMock()
        state.clear = AsyncMock()

        cb.data = "w:tasks"
        with patch.object(
            task_manage_handler,
            "cmd_tasks",
            new_callable=AsyncMock,
        ) as mock_tasks:
            await start_handler.welcome_inline_actions(cb, state, registry)
            assert mock_tasks.call_args.kwargs["telegram_user_id"] == 777

        cb.data = "w:cal"
        with patch.object(
            calendar_handler,
            "open_calendar_entry",
            new_callable=AsyncMock,
        ) as mock_cal:
            await start_handler.welcome_inline_actions(cb, state, registry)
            assert mock_cal.call_args.kwargs["telegram_user_id"] == 777

    async def test_my_tasks_back_and_done_forward_callback_user_id(
        self, registry: DatabaseRegistry
    ) -> None:
        task = await create_task(registry, telegram_user_id=777, title="Pay bill")
        cb = MagicMock()
        cb.data = f"mt:done:{task.id}"
        cb.from_user = SimpleNamespace(id=777)
        cb.message = MagicMock()
        cb.message.from_user = SimpleNamespace(id=111)  # bot ID
        cb.answer = AsyncMock()
        state = MagicMock()

        with patch.object(
            task_manage_handler,
            "_show_list",
            new_callable=AsyncMock,
        ) as mock_list:
            await task_manage_handler.handle_my_tasks_callback(cb, state, registry)
            assert mock_list.call_args.kwargs["telegram_user_id"] == 777

        cb.data = "mt:back"
        with patch.object(
            task_manage_handler,
            "_show_list",
            new_callable=AsyncMock,
        ) as mock_list:
            await task_manage_handler.handle_my_tasks_callback(cb, state, registry)
            assert mock_list.call_args.kwargs["telegram_user_id"] == 777

    async def test_my_tasks_invalid_task_id_ignored(
        self, registry: DatabaseRegistry
    ) -> None:
        cb = MagicMock()
        cb.data = "mt:o:not-an-int"
        cb.from_user = SimpleNamespace(id=777)
        cb.message = MagicMock()
        cb.answer = AsyncMock()
        state = MagicMock()

        await task_manage_handler.handle_my_tasks_callback(cb, state, registry)
        cb.answer.assert_not_awaited()


class TestConnectCalendarStateLeak:
    async def test_does_not_build_extra_auth_url_when_connected(
        self, registry: DatabaseRegistry, monkeypatch
    ) -> None:
        await create_google_credential(registry, telegram_user_id=777)
        monkeypatch.setattr(
            calendar_handler,
            "get_settings",
            lambda: SimpleNamespace(GOOGLE_CLIENT_ID="cid"),
        )
        message = MagicMock()
        message.from_user = SimpleNamespace(id=777)
        message.answer = AsyncMock()

        with (
            patch.object(
                calendar_handler,
                "_build_auth_url",
                new_callable=AsyncMock,
                return_value="https://accounts.google.com/auth",
            ) as mock_build,
            patch.object(
                calendar_handler,
                "send_calendar_hub",
                new_callable=AsyncMock,
            ) as mock_hub,
        ):
            await calendar_handler.cmd_connect_calendar(message, registry)
            mock_build.assert_not_awaited()
            mock_hub.assert_awaited_once()


class TestTelegramMarkdownEscaping:
    @pytest.mark.asyncio
    async def test_send_reminder_escapes_title_and_location(
        self, registry: DatabaseRegistry, monkeypatch
    ) -> None:
        task = await create_task(
            registry,
            telegram_user_id=777,
            title="Fix_bug *now* [prod]",
            location="Office_A",
            scheduled_at=datetime.now(UTC) + timedelta(hours=2),
        )
        rem = await create_reminder(
            registry,
            task_id=task.id,
            remind_at=datetime.now(UTC) + timedelta(minutes=5),
        )
        fake_bot = MagicMock()
        fake_bot.send_message = AsyncMock()
        fake_bot.session = MagicMock()
        fake_bot.session.close = AsyncMock()

        monkeypatch.setattr(
            "app.workers.tasks.get_settings",
            lambda: SimpleNamespace(
                TELEGRAM_BOT_TO_DO_TOKEN="tok",
                TIMEZONE="UTC",
            ),
        )
        with (
            patch(
                "app.workers.tasks.get_worker_registry",
                new_callable=AsyncMock,
                return_value=registry,
            ),
            patch("app.workers.tasks.Bot", return_value=fake_bot),
        ):
            await send_reminder(rem.id)

        sent_text = fake_bot.send_message.call_args.kwargs["text"]
        assert r"Fix\_bug \*now\* \[prod]" in sent_text
        assert r"Office\_A" in sent_text
        assert fake_bot.send_message.call_args.kwargs["parse_mode"] == "Markdown"
        updated = await registry.tasks.get_reminder(rem.id)
        assert updated is not None
        assert updated.sent is True
