"""Feedback listing, curated public reviews, and admin notifications."""

from datetime import UTC, datetime
from html import escape

from app.core.email import (
    get_email_backend,
    render_feedback_notification_email,
    render_feedback_notification_plain,
)
from app.core.logging import logger
from app.core.pagination import build_paginated
from app.core.utils import DEFAULT_PER_PAGE, paginate_params
from app.db.documents.feedback import Feedback
from app.db.registry import DatabaseRegistry
from app.schemas.feedback import (
    FeedbackListResponse,
    FeedbackResponse,
    PublicReviewItem,
    PublicReviewListResponse,
)
from app.settings import Settings

PRELOADED_PUBLIC_REVIEWS: tuple[PublicReviewItem, ...] = (
    PublicReviewItem(
        id=-1,
        author_name="Elena K.",
        theme="Backend Architecture",
        rating=5,
        message=(
            "Clean FastAPI and Vue separation. The CV reads quickly and the "
            "live utilities prove the engineering claims without clutter."
        ),
        created_at=datetime(2026, 11, 18, 10, 30, tzinfo=UTC),
    ),
    PublicReviewItem(
        id=-2,
        author_name="Marcus T.",
        theme="Developer Utilities",
        rating=5,
        message=(
            "The QR generator and password tool are fast, crisp on mobile, and "
            "respect privacy by keeping everything client-side or ephemeral."
        ),
        created_at=datetime(2026, 11, 29, 15, 15, tzinfo=UTC),
    ),
    PublicReviewItem(
        id=-3,
        author_name="Priya S.",
        theme="Weather & Recipes",
        rating=5,
        message=(
            "Open-Meteo weather lookup with local timezones and the tag-filtered "
            "recipe showcase feel cohesive and thoughtfully designed."
        ),
        created_at=datetime(2026, 12, 7, 9, 45, tzinfo=UTC),
    ),
    PublicReviewItem(
        id=-4,
        author_name="Daniel R.",
        theme="UI & Performance",
        rating=4,
        message=(
            "Quiet zinc layout, readable typography in both themes, and instant "
            "navigation across the portfolio and news digest."
        ),
        created_at=datetime(2026, 12, 16, 18, 20, tzinfo=UTC),
    ),
)


def _compute_average_rating(items: list[PublicReviewItem]) -> float | None:
    ratings = [item.rating for item in items if item.rating is not None]
    if not ratings:
        return None
    return round(sum(ratings) / len(ratings), 1)


async def list_feedback(
    registry: DatabaseRegistry,
    *,
    page: int = 1,
    per_page: int = DEFAULT_PER_PAGE,
    status: str | None = None,
    sort: str = "created_desc",
) -> FeedbackListResponse:
    """List feedback entries with optional status filter and created_at sort."""
    if registry.feedback is None:
        msg = "Feedback repository is not initialized"
        raise RuntimeError(msg)

    offset, limit = paginate_params(page, per_page)
    filters: dict[str, str] = {}
    if status:
        filters["status"] = status
    created_dir = 1 if sort == "created_asc" else -1
    items = await registry.feedback.list(
        offset=offset,
        limit=limit,
        sort=[("created_at", created_dir)],
        **filters,
    )
    total = await registry.feedback.count(**filters)
    responses = [FeedbackResponse.model_validate(item) for item in items]
    safe_page = max(1, page)
    return build_paginated(
        responses,
        total=total,
        page=safe_page,
        per_page=limit,
        response_cls=FeedbackListResponse,
    )


async def list_public_reviews(
    registry: DatabaseRegistry,
    *,
    limit: int = 24,
) -> PublicReviewListResponse:
    """Return approved public reviews, falling back to curated preloaded reviews."""
    if registry.feedback is None:
        items = list(PRELOADED_PUBLIC_REVIEWS)
        return PublicReviewListResponse(
            items=items,
            total=len(items),
            average_rating=_compute_average_rating(items),
            preloaded=True,
        )

    rows = await registry.feedback.list(
        offset=0,
        limit=max(1, min(limit, 50)),
        sort=[("created_at", -1)],
        is_public=True,
    )
    if not rows:
        items = list(PRELOADED_PUBLIC_REVIEWS)
        return PublicReviewListResponse(
            items=items,
            total=len(items),
            average_rating=_compute_average_rating(items),
            preloaded=True,
        )

    items = [
        PublicReviewItem(
            id=row.id,
            author_name=row.author_name.strip() or "Verified visitor",
            theme=row.theme,
            message=row.message,
            rating=row.rating,
            created_at=row.created_at,
        )
        for row in rows
    ]
    total = await registry.feedback.count(is_public=True)
    return PublicReviewListResponse(
        items=items,
        total=total,
        average_rating=_compute_average_rating(items),
        preloaded=False,
    )


def build_feedback_telegram_text(entry: Feedback, *, base_url: str) -> str:
    """Format an HTML Telegram notification with review metadata and admin links."""
    truncated = entry.message[:500] + ("..." if len(entry.message) > 500 else "")
    root = base_url.rstrip("/")
    admin_link = f"{root}/admin/feedback?focus={entry.id}"
    reply_link = f"{root}/tools/send-email?feedback_id={entry.id}"
    author = entry.author_name.strip()
    sender = (
        f"{escape(author)} ({escape(entry.email)})" if author else escape(entry.email)
    )
    rating_line = (
        f"<b>Rating:</b> {entry.rating}/5\n" if entry.rating is not None else ""
    )
    return (
        f"<b>New review</b> from {sender}\n"
        f"<b>Topic:</b> {escape(entry.theme)}\n"
        f"{rating_line}---\n"
        f"{escape(truncated)}\n\n"
        f'<a href="{reply_link}">Reply (preloaded)</a> · '
        f'<a href="{admin_link}">Open in admin</a>'
    )


async def notify_admin_email_of_feedback(entry: Feedback, settings: Settings) -> None:
    """Email the site admin with full review details and preloaded reply link."""
    recipient = settings.ALLOWED_EMAIL.strip()
    if not recipient:
        return

    submitted_at = entry.created_at.strftime("%Y-%m-%d %H:%M UTC")
    subject = f"[Portfolio Review] {entry.theme}"
    if entry.rating is not None:
        subject = f"[Portfolio Review · {entry.rating}/5] {entry.theme}"

    html = render_feedback_notification_email(
        feedback_id=entry.id,
        author_name=entry.author_name,
        sender_email=entry.email,
        theme=entry.theme,
        message=entry.message,
        rating=entry.rating,
        submitted_at=submitted_at,
        base_url=settings.BASE_URL,
    )
    plain = render_feedback_notification_plain(
        feedback_id=entry.id,
        author_name=entry.author_name,
        sender_email=entry.email,
        theme=entry.theme,
        message=entry.message,
        rating=entry.rating,
        submitted_at=submitted_at,
        base_url=settings.BASE_URL,
    )
    try:
        backend = get_email_backend()
        await backend.send(
            recipient,
            subject,
            html,
            plain,
            reply_to=entry.email,
        )
    except Exception as exc:
        logger.warning(
            "Admin feedback email notification failed",
            context={"feedback_id": entry.id, "error": str(exc)},
        )
