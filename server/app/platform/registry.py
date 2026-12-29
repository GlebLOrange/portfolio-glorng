"""Canonical catalog of platform services exposed in admin and API."""

from dataclasses import dataclass
from typing import Literal

ServiceSlug = Literal[
    "news",
    "url-shortener",
    "calculator",
    "password-generator",
    "qr-generator",
    "weather",
    "feedback",
    "reviews",
    "news-sources",
    "audit",
    "app-logs",
    "search",
    "api-docs",
    "db-maintenance",
]

Capability = Literal["read", "write", "schedule"]

Category = Literal["productivity", "content", "utilities", "operations"]


@dataclass(frozen=True)
class PlatformService:
    slug: str
    name: str
    category: str
    description: str
    api_prefix: str
    admin_route: str
    # ToolIcon slug (same as service slug); never emoji.
    icon: str
    capabilities: tuple[str, ...]
    external: bool = False
    public: bool = False
    public_route: str | None = None


PLATFORM_SERVICES: tuple[PlatformService, ...] = (
    PlatformService(
        slug="news",
        name="manage news",
        category="content",
        description="curated worldwide news digest with source attribution",
        api_prefix="/tools/news",
        admin_route="/admin/news",
        icon="news",
        capabilities=("read", "write"),
    ),
    PlatformService(
        slug="url-shortener",
        name="url shortener",
        category="content",
        description="create and manage short urls",
        api_prefix="/url-shortener",
        admin_route="/shortener",
        icon="url-shortener",
        capabilities=("read", "write"),
        public=True,
    ),
    PlatformService(
        slug="calculator",
        name="calculator",
        category="utilities",
        description="quick math calculations",
        api_prefix="/calculator",
        admin_route="/calculator",
        icon="calculator",
        capabilities=("read",),
        public=True,
    ),
    PlatformService(
        slug="password-generator",
        name="password generator",
        category="utilities",
        description="generate strong random passwords",
        api_prefix="/password-generator",
        admin_route="/password-generator",
        icon="password-generator",
        capabilities=("read",),
        public=True,
    ),
    PlatformService(
        slug="qr-generator",
        name="qr generator",
        category="utilities",
        description="generate qr codes; save and list your own library",
        api_prefix="/qr-generator",
        admin_route="/qr-generator",
        icon="qr-generator",
        capabilities=("read", "write"),
        public=True,
    ),
    PlatformService(
        slug="weather",
        name="weather",
        category="utilities",
        description="weather lookup, saved locations, and local time",
        api_prefix="/weather",
        admin_route="/weather",
        icon="weather",
        capabilities=("read",),
        public=True,
    ),
    PlatformService(
        slug="feedback",
        name="feedback",
        category="operations",
        description="read visitor feedback messages",
        api_prefix="/feedback",
        admin_route="/admin/feedback",
        icon="feedback",
        capabilities=("read", "write"),
    ),
    PlatformService(
        slug="reviews",
        name="reviews",
        category="content",
        description="visitor reviews and moderated public showcase",
        api_prefix="/feedback/public",
        admin_route="/reviews",
        icon="reviews",
        capabilities=("read",),
        public=True,
    ),
    PlatformService(
        slug="news-sources",
        name="manage news sources",
        category="content",
        description="manage rss sources for the public news page",
        api_prefix="/tools/news/sources",
        admin_route="/admin/news/sources",
        icon="news-sources",
        capabilities=("read", "write"),
    ),
    PlatformService(
        slug="audit",
        name="audit logs",
        category="operations",
        description="review security and domain change events",
        api_prefix="/audit",
        admin_route="/admin/audit-logs",
        icon="audit",
        capabilities=("read",),
    ),
    PlatformService(
        slug="app-logs",
        name="app logs",
        category="operations",
        description="browse persisted application log entries",
        api_prefix="/app-logs",
        admin_route="/admin/app-logs",
        icon="app-logs",
        capabilities=("read",),
    ),
    PlatformService(
        slug="search",
        name="search",
        category="operations",
        description="keyword search across admin indexed content",
        api_prefix="/search",
        admin_route="/admin/search",
        icon="search",
        capabilities=("read",),
    ),
    PlatformService(
        slug="api-docs",
        name="api docs",
        category="operations",
        description="swagger api documentation",
        api_prefix="/docs",
        admin_route="/api/docs",
        icon="api-docs",
        capabilities=("read",),
        external=True,
    ),
    PlatformService(
        slug="db-maintenance",
        name="db maintenance",
        category="operations",
        description="backup, sync, cleanup, or seed with a captcha gate",
        api_prefix="/admin/maintenance",
        admin_route="/admin/db-maintenance",
        icon="db-maintenance",
        capabilities=(),
    ),
)

CATEGORY_LABELS: dict[str, str] = {
    "productivity": "productivity",
    "content": "content",
    "utilities": "utilities",
    "operations": "operations",
}
