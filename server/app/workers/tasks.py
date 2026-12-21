"""Background job coroutines: emails, reminders, sync queue, cleanup."""

import hashlib
import html
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from aiogram import Bot

from app.core.email import (
    get_email_backend,
    render_reset_email,
    render_reset_email_plain,
    render_verification_email,
    render_verification_email_plain,
)
from app.core.logging import logger
from app.core.redis import cache_set_nx, security_delete
from app.core.redis_keys import EMAIL_DISPATCH_PREFIX
from app.core.telegram import notify_admin
from app.core.utils import format_scheduled_at
from app.db.documents.task import SyncStatus, TaskStatus
from app.db.worker_registry import get_worker_registry
from app.services.task import complete_past_due_tasks, delete_old_tasks
from app.settings import get_settings
from app.todobot.keyboards.task import reminder_actions
from app.todobot.utils.markdown import escape_md

_EMAIL_DISPATCH_TTL = {
    "verify": 60 * 60 * 25,  # verification JWT is 24h
    "reset": 60 * 60 * 2,  # reset JWT is 1h
}


def _email_dispatch_key(purpose: str, token: str) -> str:
    digest = hashlib.sha256(token.encode()).hexdigest()
    return f"{EMAIL_DISPATCH_PREFIX}{purpose}:{digest}"


# --- Email jobs ---


async def _send_email(
    email: str,
    token: str,
    purpose: str,
    subject: str,
    render_html_fn: Callable[[str, str], str],
    render_plain_fn: Callable[[str, str], str],
) -> None:
    """Send email once per token. Claim before send; release claim on failure."""
    key = _email_dispatch_key(purpose, token)
    ttl = _EMAIL_DISPATCH_TTL[purpose]
    claimed = await cache_set_nx(key, "1", ttl)
    if claimed is False:
        logger.info(
            "Skipping duplicate email dispatch",
            context={"to": email, "purpose": purpose},
        )
        return

    settings = get_settings()
    backend = get_email_backend()
    html_body = render_html_fn(token, settings.BASE_URL)
    plain = render_plain_fn(token, settings.BASE_URL)
    try:
        await backend.send(email, subject, html_body, plain)
    except Exception:
        await security_delete(key)
        raise
    logger.info("Email sent", context={"to": email, "subject": subject})


async def send_verification_email(email: str, token: str) -> None:
    await _send_email(
        email,
        token,
        "verify",
        "Verify your email - Gleb.Y",
        render_verification_email,
        render_verification_email_plain,
    )


async def send_reset_email(email: str, token: str) -> None:
    await _send_email(
        email,
        token,
        "reset",
        "Password reset - Gleb.Y",
        render_reset_email,
        render_reset_email_plain,
    )


# --- Reminder jobs ---


async def send_reminder(reminder_id: int) -> None:
    """Send a Telegram reminder message for a scheduled reminder."""
    settings = get_settings()
    if not settings.TELEGRAM_BOT_TO_DO_TOKEN:
        logger.warning("No bot token, skipping reminder")
        return

    registry = await get_worker_registry()
    if registry.tasks is None:
        logger.warning("Tasks repository unavailable, skipping reminder")
        return

    rem = await registry.tasks.get_reminder(reminder_id)
    if not rem or rem.sent:
        return

    task = await registry.tasks.get_or_none(rem.task_id)
    if not task or task.status != TaskStatus.PENDING:
        return

    bot = Bot(token=settings.TELEGRAM_BOT_TO_DO_TOKEN)
    try:
        scheduled = format_scheduled_at(task.scheduled_at)
        text = f"Reminder: *{escape_md(task.title)}*\nScheduled: {scheduled}"
        if task.location:
            text += f"\nLocation: {escape_md(task.location)}"

        await bot.send_message(
            chat_id=task.telegram_user_id,
            text=text,
            reply_markup=reminder_actions(task.id),
            parse_mode="Markdown",
        )
        await registry.tasks.update_reminder(rem.id, sent=True)
        logger.info(
            "Reminder sent",
            context={"reminder_id": rem.id, "task_id": task.id},
        )
    finally:
        await bot.session.close()


# --- Periodic jobs ---


async def check_overdue_tasks() -> None:
    """Auto-complete pending tasks past their scheduled time."""
    registry = await get_worker_registry()
    count = await complete_past_due_tasks(registry)
    if count:
        logger.info(
            "Past-due tasks auto-completed",
            context={"count": count},
        )


async def cleanup_old_tasks() -> None:
    """Delete tasks older than 4 months."""
    registry = await get_worker_registry()
    deleted = await delete_old_tasks(registry, months=4)
    if deleted:
        logger.info("Old tasks cleaned up", context={"deleted": deleted})


async def cleanup_expired_shares() -> None:
    """Delete expired file-share rows and disk files."""
    from app.services import fileshare as fileshare_svc

    registry = await get_worker_registry()
    stats = await fileshare_svc.cleanup_expired(registry)
    if stats["deleted_rows"] or stats["errors"]:
        logger.info("Expired file shares cleaned up", context=stats)


async def process_sync_queue() -> None:
    """Process pending Google Calendar sync items using atomic claims."""
    registry = await get_worker_registry()
    if registry.tasks is None:
        return

    from app.services.calendar import sync_task_to_google

    for _ in range(10):
        now = datetime.now(UTC)
        item = await registry.tasks.claim_next_pending_sync(
            now=now,
            lease_seconds=120,
        )
        if item is None:
            break

        try:
            skip_reason = await sync_task_to_google(registry, item)
            if skip_reason:
                item.status = SyncStatus.FAILED
                item.last_error = skip_reason
                logger.warning(
                    "Sync item skipped",
                    context={"queue_id": item.id, "reason": skip_reason},
                )
                if not item.error_notified:
                    await notify_admin(
                        "<b>Calendar sync skipped</b>\n"
                        f"Queue ID: {item.id}\n"
                        f"Reason: {html.escape(skip_reason)}",
                    )
                    item.error_notified = True
            else:
                item.status = SyncStatus.COMPLETED
        except Exception as exc:
            item.attempts += 1
            item.last_error = str(exc)[:500]
            if item.attempts >= 5:
                item.status = SyncStatus.FAILED
                logger.error(
                    "Sync permanently failed",
                    error=exc,
                    context={"queue_id": item.id},
                )
                if not item.error_notified:
                    await notify_admin(
                        "<b>Calendar sync failed</b>\n"
                        f"Queue ID: {item.id}\n"
                        f"Error: {html.escape(str(exc)[:200])}",
                    )
                    item.error_notified = True
            else:
                backoff = [60, 300, 900, 3600]
                delay = backoff[min(item.attempts - 1, len(backoff) - 1)]
                item.status = SyncStatus.PENDING
                item.next_retry_at = now + timedelta(seconds=delay)
        await registry.tasks.update_sync(item)


async def ingest_news() -> None:
    """Ingest trusted news feeds when enabled."""
    settings = get_settings()
    if not settings.NEWS_INGEST_ENABLED:
        return
    from app.services.audit import AuditService
    from app.services.news import NewsService
    from app.services.news_ingest import NewsIngestService

    registry = await get_worker_registry()
    result = await NewsIngestService(
        NewsService(registry, AuditService(registry))
    ).ingest()
    if result.processed or result.failed:
        logger.info("News ingest completed", context=result.model_dump())


async def publish_news_telegram(article_id: int) -> None:
    """Publish one curated news article to Telegram."""
    settings = get_settings()
    if not settings.NEWS_TELEGRAM_BOT_TOKEN or not settings.NEWS_TELEGRAM_CHANNEL_ID:
        return
    from app.services.audit import AuditService
    from app.services.news import NewsService
    from app.services.news.telegram import publish_news_article_to_telegram

    registry = await get_worker_registry()
    news_svc = NewsService(registry, AuditService(registry))
    article = await news_svc.require_article(article_id)
    if article.telegram_message_id is not None:
        logger.info(
            "Skipping duplicate Telegram news publish",
            context={
                "article_id": article_id,
                "telegram_message_id": article.telegram_message_id,
            },
        )
        return
    message_id = await publish_news_article_to_telegram(article)
    await news_svc.set_telegram_message_id(article_id, message_id)


async def run_health_checks() -> None:
    """Probe due health monitors."""
    if not get_settings().UNTRUSTED_URL_TOOLS_ENABLED:
        return
    from app.services.health_checker import HealthMonitorService

    registry = await get_worker_registry()
    if registry.health_monitors is None:
        return
    checked = await HealthMonitorService(registry).run_due_checks()
    if checked:
        logger.info("Health checks completed", context={"checked": checked})


async def cleanup_health_results() -> None:
    """Delete health check results older than retention window."""
    from app.services.health_checker import HealthMonitorService

    registry = await get_worker_registry()
    if registry.health_check_results is None:
        return
    deleted = await HealthMonitorService(registry).cleanup_old_results()
    if deleted:
        logger.info("Health check results cleaned up", context={"deleted": deleted})
