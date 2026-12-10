from html import escape

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.email import _wrap_email, render_plain_text
from app.core.text import sanitize_email_subject


class EmailSend(BaseModel):
    to: EmailStr
    subject: str = Field(
        min_length=1,
        max_length=255,
        description="Plain-text subject line (no line breaks).",
    )
    body: str = Field(min_length=1, max_length=5000)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "to": "user@example.com",
                "subject": "Hello from Gleb.Y",
                "body": "This is a test message.",
            }
        }
    )

    @field_validator("subject")
    @classmethod
    def validate_subject(cls, value: str) -> str:
        return sanitize_email_subject(value)


class EmailEnvelope(BaseModel):
    """Non-secret From / Reply-To for the send-email tool UI."""

    from_address: str
    reply_to: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "from_address": "noreply@example.com",
                "reply_to": "operator@example.com",
            }
        }
    )


class EmailPreview(BaseModel):
    html: str
    from_address: str
    reply_to: str
    to: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "html": "<html><body><p>Preview</p></body></html>",
                "from_address": "noreply@example.com",
                "reply_to": "operator@example.com",
                "to": "user@example.com",
            },
        },
    )


def render_email_html(data: EmailSend, *, site_url: str | None = None) -> str:
    """Escape user body and wrap in the site email template."""
    safe_body = escape(data.body).replace("\n", "<br>")
    return _wrap_email(
        data.subject,
        f"<p>{safe_body}</p>",
        site_url=site_url,
    )


def render_email_plain(data: EmailSend) -> str:
    """Plain-text multipart body for the send-email tool."""
    return render_plain_text(data.subject, data.body.split("\n"))
