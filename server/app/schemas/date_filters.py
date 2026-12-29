"""Shared query models for date filters."""

from datetime import date
from typing import Annotated, Self

from fastapi import Query
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


class DateRangeFilter(BaseModel):
    """Inclusive calendar date range for list filters."""

    model_config = ConfigDict(extra="forbid")

    date_from: date | None = Field(
        None,
        description="Inclusive start date (YYYY-MM-DD).",
    )
    date_to: date | None = Field(
        None,
        description="Inclusive end date (YYYY-MM-DD).",
    )

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if (
            self.date_from is not None
            and self.date_to is not None
            and self.date_from > self.date_to
        ):
            msg = "date_from must not be after date_to"
            raise ValueError(msg)
        return self


class AuditDateFilter(DateRangeFilter):
    """Audit event list date filters."""


def _parse_filter(model: type[DateRangeFilter], **kwargs: object) -> DateRangeFilter:
    try:
        return model(**kwargs)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc


def audit_date_filter(
    date_from: Annotated[
        date | None,
        Query(description="Inclusive start date (YYYY-MM-DD)."),
    ] = None,
    date_to: Annotated[
        date | None,
        Query(description="Inclusive end date (YYYY-MM-DD)."),
    ] = None,
) -> AuditDateFilter:
    """Build validated audit date filters from query params."""
    result = _parse_filter(
        AuditDateFilter,
        date_from=date_from,
        date_to=date_to,
    )
    return result  # type: ignore[return-value]


class NewsDateFilter(DateRangeFilter):
    """Public news list date filters on source_published_at."""


def news_date_filter(
    date_from: Annotated[
        date | None,
        Query(description="Inclusive start date (YYYY-MM-DD)."),
    ] = None,
    date_to: Annotated[
        date | None,
        Query(description="Inclusive end date (YYYY-MM-DD)."),
    ] = None,
) -> NewsDateFilter:
    """Build validated news date filters from query params."""
    result = _parse_filter(
        NewsDateFilter,
        date_from=date_from,
        date_to=date_to,
    )
    return result  # type: ignore[return-value]
