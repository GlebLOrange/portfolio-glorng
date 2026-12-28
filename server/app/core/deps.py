from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from redis.asyncio import Redis

from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.permissions import permission_key, user_has_permission
from app.core.redis import get_redis_client, is_token_blacklisted
from app.core.security import decode_token, require_matching_session_version
from app.db.deps import DbRegistry
from app.db.documents.user import User
from app.db.registry import DatabaseRegistry
from app.platform.registry import Capability, ServiceSlug
from app.services.ai_chat import GroqChatService
from app.services.app_log import AppLogService
from app.services.audit import AuditService
from app.services.currency import CurrencyService
from app.services.expense import ExpenseService
from app.services.expense_category import ExpenseCategoryService
from app.services.health_checker import HealthMonitorService
from app.services.news import NewsService
from app.services.qr_generator import QrLibraryService
from app.services.recipe import RecipeService
from app.services.search_index import SearchIndexService
from app.services.task import TaskService
from app.services.task_intake import TaskIntakeService
from app.services.url import UrlService
from app.services.user import get_user_by_public_id
from app.services.weather import WeatherService
from app.services.weather_location import WeatherLocationService
from app.settings import Settings, get_settings
from app.workers.queue import JobQueue, get_job_queue

AppSettings = Annotated[Settings, Depends(get_settings)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

RedisClient = Annotated[Redis, Depends(get_redis_client)]


async def _resolve_user_from_token(
    registry: DatabaseRegistry,
    raw_token: str,
    *,
    strict: bool = False,
    request: Request | None = None,
) -> User | None:
    payload: dict | None = None
    if request is not None:
        cached_raw = getattr(request.state, "access_token_raw", None)
        cached_payload = getattr(request.state, "access_token_payload", None)
        if cached_raw == raw_token and isinstance(cached_payload, dict):
            payload = cached_payload

    if payload is None:
        try:
            payload = decode_token(raw_token)
        except ValueError:
            if strict:
                raise UnauthorizedError("Invalid token") from None
            return None
        if request is not None:
            request.state.access_token_raw = raw_token
            request.state.access_token_payload = payload

    if payload.get("type") != "access":
        if strict:
            raise UnauthorizedError("Invalid token type")
        return None

    jti = payload.get("jti", "")
    if await is_token_blacklisted(jti):
        if strict:
            raise UnauthorizedError("Token has been revoked")
        return None

    user_sub = payload.get("sub")
    if not user_sub:
        if strict:
            raise UnauthorizedError("Invalid token payload")
        return None

    # Skip Redis user cache on the auth path so revoke/demote is immediate.
    user = await get_user_by_public_id(registry, str(user_sub), use_cache=False)
    if not user:
        if strict:
            raise UnauthorizedError("User not found")
        return None

    try:
        require_matching_session_version(payload, user.session_version)
    except ValueError:
        if strict:
            raise UnauthorizedError("Token has been revoked") from None
        return None

    if not user.is_verified:
        if strict:
            raise ForbiddenError("Email not verified")
        return None

    settings = get_settings()
    if settings.is_managed_surface() or settings.is_resume_surface():
        owner = settings.ALLOWED_EMAIL.strip().lower()
        if not owner or user.email.strip().lower() != owner:
            if strict:
                raise ForbiddenError("Login is limited to the site admin")
            return None

    return user


def require_auth_surface_open(settings: AppSettings) -> None:
    """Allow single-owner auth on dev and managed showcase, not static resume."""
    if settings.is_resume_surface():
        raise NotFoundError("Not found")


def require_full_auth_surface(settings: AppSettings) -> None:
    """Block secondary account/recovery routes on resume and managed surfaces."""
    if settings.is_resume_surface() or settings.is_managed_surface():
        raise NotFoundError("Not found")


async def get_current_user(
    request: Request,
    registry: DbRegistry,
    token: Annotated[str | None, Depends(oauth2_scheme)] = None,
) -> User:
    raw_token = token or request.cookies.get("access_token")
    if not raw_token:
        raise UnauthorizedError("Not authenticated")

    user = await _resolve_user_from_token(
        registry,
        raw_token,
        strict=True,
        request=request,
    )
    if user is None:
        raise UnauthorizedError("Not authenticated")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_optional_current_user(
    request: Request,
    registry: DbRegistry,
    token: Annotated[str | None, Depends(oauth2_scheme)] = None,
) -> User | None:
    """Return the authenticated user when a valid session exists."""
    raw_token = token or request.cookies.get("access_token")
    if not raw_token:
        return None

    return await _resolve_user_from_token(registry, raw_token, request=request)


OptionalUser = Annotated[User | None, Depends(get_optional_current_user)]


def require_capability(
    slug: ServiceSlug,
    capability: Capability,
) -> Callable[..., object]:
    """FastAPI dependency factory for a platform permission."""

    key = permission_key(slug, capability)

    async def _dep(user: CurrentUser) -> User:
        if not user_has_permission(user, key):
            raise ForbiddenError(f"Permission required: {key}")
        return user

    return _dep


def require_expenses_enabled(settings: AppSettings) -> None:
    """Reject expenses and expense-calculator routes when the feature flag is off.

    On ``PUBLIC_SURFACE=managed``, visibility is governed by ``swarm-board``'s
    ``portfolio-tools.yaml`` via ``require_public_tool_enabled("expenses")``.
    """
    from app.core.exceptions import ApiError

    if settings.is_managed_surface():
        return
    if not settings.EXPENSES_ENABLED:
        raise ApiError(503, "Expenses is disabled")


AuthorizedUser = CurrentUser


async def require_admin(user: CurrentUser) -> User:
    """Backward-compatible alias: requires platform superuser."""
    if not user_has_permission(user, "platform:superuser"):
        raise ForbiddenError("Admin access required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def get_groq_chat_service(settings: AppSettings) -> GroqChatService:
    """Build Groq chat service or raise when the API key is missing."""
    if not settings.GROQ_API_KEY.strip():
        from app.core.exceptions import ApiError

        raise ApiError(503, "Groq API key is not configured")
    return GroqChatService(
        api_key=settings.GROQ_API_KEY,
        model=settings.GROQ_CHAT_MODEL,
        base_url=settings.GROQ_API_BASE_URL,
    )


GroqChatServiceDep = Annotated[GroqChatService, Depends(get_groq_chat_service)]


def get_search_index_service(registry: DbRegistry) -> SearchIndexService:
    return SearchIndexService(registry)


SearchIndexServiceDep = Annotated[SearchIndexService, Depends(get_search_index_service)]


def get_job_queue_dep() -> JobQueue:
    return get_job_queue()


JobQueueDep = Annotated[JobQueue, Depends(get_job_queue_dep)]


def get_currency_service() -> CurrencyService:
    return CurrencyService()


CurrencyServiceDep = Annotated[CurrencyService, Depends(get_currency_service)]


def get_expense_category_service(registry: DbRegistry) -> ExpenseCategoryService:
    return ExpenseCategoryService(registry)


ExpenseCategoryServiceDep = Annotated[
    ExpenseCategoryService,
    Depends(get_expense_category_service),
]


def get_expense_service(
    registry: DbRegistry,
    currency_svc: CurrencyServiceDep,
) -> ExpenseService:
    return ExpenseService(registry, currency_svc=currency_svc)


ExpenseServiceDep = Annotated[ExpenseService, Depends(get_expense_service)]


def get_audit_service(registry: DbRegistry) -> AuditService:
    return AuditService(registry)


AuditServiceDep = Annotated[AuditService, Depends(get_audit_service)]


def get_task_service(
    registry: DbRegistry,
    audit_svc: AuditServiceDep,
) -> TaskService:
    return TaskService(registry, audit_svc)


TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


def get_task_intake_service(
    registry: DbRegistry,
    task_svc: TaskServiceDep,
) -> TaskIntakeService:
    return TaskIntakeService(registry, task_svc)


TaskIntakeServiceDep = Annotated[TaskIntakeService, Depends(get_task_intake_service)]


def get_recipe_service(
    registry: DbRegistry,
    audit_svc: AuditServiceDep,
    search_svc: SearchIndexServiceDep,
) -> RecipeService:
    return RecipeService(registry, audit_svc, search_svc)


RecipeServiceDep = Annotated[RecipeService, Depends(get_recipe_service)]


def get_news_service(
    registry: DbRegistry,
    audit_svc: AuditServiceDep,
) -> NewsService:
    return NewsService(registry, audit_svc)


NewsServiceDep = Annotated[NewsService, Depends(get_news_service)]


def get_url_service(registry: DbRegistry) -> UrlService:
    return UrlService(registry)


UrlServiceDep = Annotated[UrlService, Depends(get_url_service)]


def get_qr_library_service(registry: DbRegistry) -> QrLibraryService:
    return QrLibraryService(registry)


QrLibraryServiceDep = Annotated[QrLibraryService, Depends(get_qr_library_service)]


def get_health_monitor_service(registry: DbRegistry) -> HealthMonitorService:
    return HealthMonitorService(registry)


HealthMonitorServiceDep = Annotated[
    HealthMonitorService,
    Depends(get_health_monitor_service),
]


def get_weather_service() -> WeatherService:
    return WeatherService()


WeatherServiceDep = Annotated[WeatherService, Depends(get_weather_service)]


def get_weather_location_service(registry: DbRegistry) -> WeatherLocationService:
    return WeatherLocationService(registry)


WeatherLocationServiceDep = Annotated[
    WeatherLocationService,
    Depends(get_weather_location_service),
]


def get_app_log_service(registry: DbRegistry) -> AppLogService:
    return AppLogService(registry)


AppLogServiceDep = Annotated[AppLogService, Depends(get_app_log_service)]
