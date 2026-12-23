"""Canonical catalog of platform services exposed in admin and API."""

from dataclasses import dataclass
from typing import Literal

ServiceSlug = Literal[
    "email",
    "expenses",
    "news",
    "recipes",
    "file-share",
    "url-shortener",
    "calculator",
    "password-generator",
    "qr-generator",
    "template-cards",
    "weather",
    "ai-chat",
    "data-extract",
    "health-checker",
    "feedback",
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
        slug="email",
        name="email",
        category="productivity",
        description="send styled emails",
        api_prefix="/email",
        admin_route="/tools/send-email",
        icon="email",
        capabilities=("write",),
    ),
    PlatformService(
        slug="expenses",
        name="expenses",
        category="productivity",
        description="track spending, convert currencies, sum items, and plan budgets",
        api_prefix="/expenses",
        admin_route="/expenses",
        icon="expenses",
        capabilities=("read", "write"),
    ),
    PlatformService(
        slug="recipes",
        name="recipes",
        category="content",
        description="personal recipe book and food notes",
        api_prefix="/recipes",
        admin_route="/recipes",
        icon="recipes",
        capabilities=("read", "write"),
        public=True,
    ),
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
        slug="file-share",
        name="file share",
        category="content",
        description="share files between devices",
        api_prefix="/file-share",
        admin_route="/file-share",
        icon="file-share",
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
        slug="template-cards",
        name="template cards",
        category="utilities",
        description="item-card dashboard with live calculator and QR generator",
        api_prefix="/template-cards",
        admin_route="/template-cards",
        icon="template-cards",
        capabilities=("read",),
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
        slug="ai-chat",
        name="ai chat",
        category="utilities",
        description="chat with groq from the admin panel",
        api_prefix="/ai-chat",
        admin_route="/admin/ai-chat",
        icon="ai-chat",
        capabilities=(),
    ),
    PlatformService(
        slug="data-extract",
        name="data extract",
        category="utilities",
        description="extract structured rows from csv, json, xml, and delimited files",
        api_prefix="/data-extract",
        admin_route="/data-extract",
        icon="data-extract",
        capabilities=("read", "write"),
    ),
    PlatformService(
        slug="health-checker",
        name="health checker",
        category="utilities",
        description="monitor website and api uptime, latency, ssl, and dns",
        api_prefix="/health-checker",
        admin_route="/health-checker",
        icon="health-checker",
        capabilities=("read", "write"),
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
