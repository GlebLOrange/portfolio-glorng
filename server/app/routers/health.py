import asyncio
from typing import Any

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError

from app.core.mongodb import get_mongodb_client, is_mongodb_enabled
from app.core.redis import get_redis_client, get_redis_memory_info
from app.settings import Settings, get_settings

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Health check",
    description="Liveness probe; confirms the API process is running.",
)
async def health() -> dict[str, str]:
    return {"status": "ok"}


async def _check_mongodb(settings: Settings) -> str:
    if settings.enable_mongodb() and is_mongodb_enabled():
        try:
            await get_mongodb_client().admin.command("ping")
            return "ok"
        except Exception:
            return "error"
    if settings.enable_mongodb():
        return "error"
    return "skipped"


async def _check_redis() -> tuple[str, dict[str, Any] | None]:
    """Return redis status and optional memory stats for readiness."""
    try:
        pong = await get_redis_client().ping()
        if not pong:
            return "error", None
        memory = await get_redis_memory_info()
        status = "warn" if memory.get("warning") else "ok"
        return status, {
            "used_memory": memory["used_memory"],
            "maxmemory": memory["maxmemory"],
            "maxmemory_policy": memory["maxmemory_policy"],
        }
    except RedisError:
        return "error", None


@router.get(
    "/ready",
    summary="Readiness check",
    description="Readiness probe; verifies MongoDB and Redis.",
)
async def ready(
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    mongo_status, redis_result = await asyncio.gather(
        _check_mongodb(settings),
        _check_redis(),
    )
    redis_status, redis_memory = redis_result

    checks: dict[str, Any] = {}
    if mongo_status != "skipped":
        checks["mongodb"] = mongo_status
    checks["redis"] = redis_status
    if redis_memory is not None:
        checks["redis_memory"] = redis_memory

    critical_checks = {
        key: value for key, value in checks.items() if key in {"mongodb", "redis"}
    }
    all_ok = all(value in {"ok", "warn"} for value in critical_checks.values())
    status_code = status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(
        status_code=status_code,
        content={"status": "ok" if all_ok else "degraded", "checks": checks},
    )
