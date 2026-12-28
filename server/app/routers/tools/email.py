"""Outbound email tool. All routes require `email:write`."""

from fastapi import APIRouter, Depends

from app.core.deps import AuthorizedUser, require_capability
from app.core.email import get_email_backend
from app.core.rate_limit import rate_limit_email_tool
from app.core.tool_visibility import require_public_tool_enabled
from app.openapi import requires_capability
from app.schemas.common import MessageResponse
from app.schemas.email import (
    EmailEnvelope,
    EmailPreview,
    EmailSend,
    render_email_html,
    render_email_plain,
)
from app.settings import get_settings

router = APIRouter(
    prefix="/email",
    tags=["email"],
    dependencies=[
        Depends(require_public_tool_enabled("send-email")),
        Depends(require_capability("email", "write")),
        Depends(rate_limit_email_tool),
    ],
)


@router.get(
    "/envelope",
    response_model=EmailEnvelope,
    summary="Email From / Reply-To for the tool UI",
    description=requires_capability("email", "write"),
)
async def email_envelope(user: AuthorizedUser) -> EmailEnvelope:
    settings = get_settings()
    return EmailEnvelope(
        from_address=settings.SMTP_FROM,
        reply_to=user.email,
    )


@router.post(
    "/send",
    response_model=MessageResponse,
    summary="Send email",
    description=requires_capability("email", "write"),
)
async def send_email(data: EmailSend, user: AuthorizedUser) -> MessageResponse:
    settings = get_settings()
    html = render_email_html(data, site_url=settings.BASE_URL)
    plain = render_email_plain(data)
    backend = get_email_backend()
    await backend.send(
        data.to,
        data.subject,
        html,
        plain,
        reply_to=user.email,
    )
    return MessageResponse(message="Email sent")


@router.post(
    "/preview",
    response_model=EmailPreview,
    summary="Preview email HTML",
    description=requires_capability("email", "write"),
)
async def preview_email(data: EmailSend, user: AuthorizedUser) -> EmailPreview:
    settings = get_settings()
    return EmailPreview(
        html=render_email_html(data, site_url=settings.BASE_URL),
        from_address=settings.SMTP_FROM,
        reply_to=user.email,
        to=str(data.to),
    )
