from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.common import PaginatedResponse
from app.schemas.validators import validate_clean_optional, validate_clean_required


class FeedbackCreate(BaseModel):
    email: EmailStr
    theme: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1, max_length=5000)
    author_name: str = Field(default="", max_length=120)
    rating: int | None = Field(default=None, ge=1, le=5)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "author_name": "Elena K.",
                "email": "visitor@example.com",
                "theme": "Portfolio & Tools",
                "rating": 5,
                "message": "Clean architecture and genuinely useful interactive tools.",
            }
        }
    )

    @field_validator("author_name")
    @classmethod
    def clean_author_name(cls, value: str) -> str:
        return validate_clean_optional(value, max_length=120) or ""

    @field_validator("theme")
    @classmethod
    def clean_theme(cls, value: str) -> str:
        return validate_clean_required(value, max_length=255, field_name="Theme")

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        return validate_clean_required(value, max_length=5000, field_name="Message")


class FeedbackStatusUpdate(BaseModel):
    status: str = Field(pattern=r"^(read|archived)$")


class FeedbackVisibilityUpdate(BaseModel):
    is_public: bool


class FeedbackResponse(BaseModel):
    id: int
    email: str
    theme: str
    message: str
    author_name: str = ""
    rating: int | None = None
    is_public: bool = False
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FeedbackListResponse(PaginatedResponse[FeedbackResponse]):
    """Paginated feedback list."""


class PublicReviewItem(BaseModel):
    """Sanitized public review card (never exposes visitor email or inbox status)."""

    id: int
    author_name: str
    theme: str
    message: str
    rating: int | None = None
    created_at: datetime


class PublicReviewListResponse(BaseModel):
    """Curated public reviews showcase payload."""

    items: list[PublicReviewItem]
    total: int
    average_rating: float | None = None
    preloaded: bool = False
