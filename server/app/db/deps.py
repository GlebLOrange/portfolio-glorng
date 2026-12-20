"""FastAPI dependencies for database registry access."""

from typing import Annotated

from fastapi import Depends, Request

from app.core.exceptions import ApiError
from app.db.registry import DatabaseRegistry


def get_registry(request: Request) -> DatabaseRegistry:
    registry: DatabaseRegistry | None = getattr(request.app.state, "db_registry", None)
    if registry is None:
        raise ApiError(503, "Database not initialized")
    return registry


DbRegistry = Annotated[DatabaseRegistry, Depends(get_registry)]
