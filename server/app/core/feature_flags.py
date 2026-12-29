"""Feature toggles shared by API and platform catalog."""

from app.platform.registry import ServiceSlug
from app.settings import get_settings


def is_ai_search_enabled() -> bool:
    settings = get_settings()
    return settings.AI_SEARCH_ENABLED and bool(settings.GROQ_API_KEY)


def is_task_intake_ai_enabled() -> bool:
    settings = get_settings()
    return settings.TASK_INTAKE_AI_ENABLED and bool(settings.GROQ_API_KEY)


def is_service_enabled(_slug: ServiceSlug) -> bool:
    return True
