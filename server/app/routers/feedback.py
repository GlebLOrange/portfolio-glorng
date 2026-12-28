import asyncio
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.core.deps import (
    AppSettings,
    AuditServiceDep,
    AuthorizedUser,
    require_capability,
)
from app.core.exceptions import ApiError
from app.core.logging import logger
from app.core.rate_limit import RateLimiter
from app.core.telegram import notify_admin
from app.core.tool_visibility import require_public_tool_enabled
from app.core.utils import DEFAULT_PER_PAGE
from app.db.deps import DbRegistry
from app.db.documents.audit import AuditActorType, AuditCategory, AuditSource
from app.db.documents.feedback import Feedback
from app.openapi import requires_capability
from app.schemas.feedback import (
    FeedbackCreate,
    FeedbackListResponse,
    FeedbackResponse,
    FeedbackStatusUpdate,
    FeedbackVisibilityUpdate,
    PublicReviewListResponse,
)
from app.services import feedback as feedback_svc
from app.services.audit import AuditRecord
from app.services.auth import _auth_log_email
from app.services.search_indexers.feedback import index_feedback

router = APIRouter(prefix="/feedback", tags=["feedback"])

rate_limit_feedback = RateLimiter(requests=5, window=300, fail_open=False)


@router.get(
    "/public",
    response_model=PublicReviewListResponse,
    summary="List public reviews",
    description=(
        "Public endpoint — returns approved visitor reviews (or curated "
        "preloaded reviews when none are published yet). Never exposes emails."
    ),
    dependencies=[Depends(require_public_tool_enabled("reviews"))],
)
async def list_public_reviews(
    registry: DbRegistry,
    limit: Annotated[int, Query(ge=1, le=50)] = 24,
) -> PublicReviewListResponse:
    return await feedback_svc.list_public_reviews(registry, limit=limit)


@router.post(
    "",
    response_model=FeedbackResponse,
    status_code=201,
    summary="Submit review or feedback",
    description=(
        "Public endpoint — visitors can submit a review or feedback. "
        "Entries start private (`is_public=false`) and notify the admin."
    ),
    dependencies=[
        Depends(require_public_tool_enabled("reviews")),
        Depends(rate_limit_feedback),
    ],
)
async def create_feedback(
    data: FeedbackCreate,
    registry: DbRegistry,
    settings: AppSettings,
) -> Feedback:
    if registry.feedback is None:
        raise ApiError(503, "Feedback repository is not initialized")

    entry = Feedback(
        email=data.email,
        theme=data.theme,
        message=data.message,
        author_name=data.author_name,
        rating=data.rating,
        is_public=False,
    )
    entry = await registry.feedback.insert(entry)
    await index_feedback(registry, entry)
    logger.info(
        "Feedback created",
        context={
            "id": entry.id,
            "email": _auth_log_email(str(data.email)),
            "rating": entry.rating,
        },
    )

    text = feedback_svc.build_feedback_telegram_text(entry, base_url=settings.BASE_URL)
    _bg_tg = asyncio.create_task(notify_admin(text))  # noqa: RUF006
    _bg_email = asyncio.create_task(  # noqa: RUF006
        feedback_svc.notify_admin_email_of_feedback(entry, settings),
    )

    return entry


@router.get(
    "",
    response_model=FeedbackListResponse,
    summary="List feedback",
    description=requires_capability("feedback", "read"),
    dependencies=[Depends(require_capability("feedback", "read"))],
)
async def list_feedback(
    registry: DbRegistry,
    _user: AuthorizedUser,
    page: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = DEFAULT_PER_PAGE,
    status: Annotated[
        Literal["unread", "read", "archived"] | None,
        Query(description="Filter by feedback status"),
    ] = None,
    sort: Annotated[
        str,
        Query(pattern="^created_(asc|desc)$"),
    ] = "created_desc",
) -> FeedbackListResponse:
    if registry.feedback is None:
        raise ApiError(503, "Feedback repository is not initialized")
    return await feedback_svc.list_feedback(
        registry,
        page=page,
        per_page=per_page,
        status=status,
        sort=sort,
    )


@router.get(
    "/{feedback_id}",
    response_model=FeedbackResponse,
    summary="Get feedback by ID",
    description=requires_capability("feedback", "read"),
    dependencies=[Depends(require_capability("feedback", "read"))],
)
async def get_feedback(
    feedback_id: int,
    registry: DbRegistry,
    _user: AuthorizedUser,
) -> Feedback:
    if registry.feedback is None:
        raise ApiError(503, "Feedback repository is not initialized")
    return await registry.feedback.get(feedback_id)


@router.patch(
    "/{feedback_id}/status",
    response_model=FeedbackResponse,
    summary="Update feedback status",
    description=requires_capability("feedback", "write"),
    dependencies=[Depends(require_capability("feedback", "write"))],
)
async def update_feedback_status(
    feedback_id: int,
    data: FeedbackStatusUpdate,
    registry: DbRegistry,
    user: AuthorizedUser,
    audit_svc: AuditServiceDep,
) -> Feedback:
    if registry.feedback is None:
        raise ApiError(503, "Feedback repository is not initialized")

    entry = await registry.feedback.update_fields(feedback_id, status=data.status)
    await index_feedback(registry, entry)

    await audit_svc.record(
        AuditRecord(
            category=AuditCategory.DOMAIN,
            action="feedback.status_changed",
            actor_type=AuditActorType.USER,
            actor_id=user.id,
            source=AuditSource.WEB_ADMIN,
            resource_type="feedback",
            resource_id=feedback_id,
            metadata={"status": data.status},
        ),
    )
    return entry


@router.patch(
    "/{feedback_id}/visibility",
    response_model=FeedbackResponse,
    summary="Publish or hide review on /reviews",
    description=requires_capability("feedback", "write"),
    dependencies=[Depends(require_capability("feedback", "write"))],
)
async def update_feedback_visibility(
    feedback_id: int,
    data: FeedbackVisibilityUpdate,
    registry: DbRegistry,
    user: AuthorizedUser,
    audit_svc: AuditServiceDep,
) -> Feedback:
    if registry.feedback is None:
        raise ApiError(503, "Feedback repository is not initialized")

    entry = await registry.feedback.update_fields(feedback_id, is_public=data.is_public)
    await index_feedback(registry, entry)

    await audit_svc.record(
        AuditRecord(
            category=AuditCategory.DOMAIN,
            action="feedback.visibility_changed",
            actor_type=AuditActorType.USER,
            actor_id=user.id,
            source=AuditSource.WEB_ADMIN,
            resource_type="feedback",
            resource_id=feedback_id,
            metadata={"is_public": data.is_public},
        ),
    )
    return entry
