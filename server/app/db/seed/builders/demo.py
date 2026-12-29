"""Factories for demo seed data (stdlib random, no Faker).

Moved from ``app.db.seed.demo_builders``.
"""

import json
import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.permissions import permission_key
from app.db.documents.feedback import Feedback
from app.db.documents.news import NewsArticle, NewsSource
from app.db.documents.task import Task, TaskStatus
from app.platform.registry import PLATFORM_SERVICES

DEMO_READER_EMAIL = "demo.reader@random.oi"
DEMO_WRITER_EMAIL = "demo.writer@random.oi"

FEEDBACK_THEMES = (
    "Backend Architecture",
    "Developer Utilities",
    "Weather & News",
    "UI & Performance",
    "News Digest",
    "Work Inquiry",
    "Feature Request",
    "Accessibility",
)
FEEDBACK_AUTHORS = (
    "Elena K.",
    "Marcus T.",
    "Priya S.",
    "Daniel R.",
    "Sofia M.",
    "Liam W.",
    "Hannah C.",
    "Noah P.",
)
FEEDBACK_MESSAGES = (
    "Clean FastAPI and Vue separation. The CV reads quickly and the live utilities prove the engineering claims without clutter.",
    "The QR generator and password tool are fast, crisp on mobile, and keep everything client-side or ephemeral.",
    "Open-Meteo weather lookup with local timezones and the curated news digest feel cohesive and thoughtfully designed.",
    "Quiet zinc layout, readable typography in both themes, and instant navigation across the portfolio and news digest.",
    "Really like how the URL shortener clearly separates local guest preview from live short links.",
    "The news digest tag filters and clean article layout make scanning updates effortless.",
    "Great engineering portfolio — would love to connect about a senior Python backend role.",
    "Keyboard navigation and focus rings across the tools hub feel solid.",
)
FEEDBACK_STATUSES = ("unread", "unread", "read", "read", "read", "archived")

TASK_TITLES = (
    "Review PR",
    "Call dentist",
    "Buy groceries",
    "Write blog post",
    "Sync calendar",
    "Pay invoices",
    "Gym session",
    "Fix nginx config",
    "Reply to feedback",
    "Plan sprint",
    "Water plants",
    "Book flights",
    "Update dependencies",
    "Team standup",
    "Prepare presentation",
)

WRITER_TOOL_SLUGS = frozenset(
    {"url-shortener", "feedback"},
)

SHORT_URL_TARGETS = (
    "https://example.com/docs/getting-started",
    "https://github.com/glorng/portfolio",
    "https://developer.mozilla.org/en-US/docs/Web",
    "https://fastapi.tiangolo.com/",
    "https://vuejs.org/guide/introduction.html",
    "https://www.postgresql.org/docs/",
    "https://redis.io/docs/latest/",
    "https://docs.docker.com/compose/",
)

NEWS_SOURCE_FIXTURES: tuple[tuple[str, str, str], ...] = (
    ("DW", "dw.com", "https://rss.dw.com/xml/rss-en-all"),
    ("BBC News", "bbc.com", "https://www.bbc.com/"),
    ("Reuters", "reuters.com", "https://www.reuters.com/"),
    ("The Guardian", "theguardian.com", "https://www.theguardian.com/"),
    ("France 24", "france24.com", "https://www.france24.com/"),
    ("Al Jazeera", "aljazeera.com", "https://www.aljazeera.com/"),
    ("NPR", "npr.org", "https://www.npr.org/"),
    ("AP News", "apnews.com", "https://apnews.com/"),
    ("The Verge", "theverge.com", "https://www.theverge.com/"),
    ("Ars Technica", "arstechnica.com", "https://arstechnica.com/"),
    ("Wired", "wired.com", "https://www.wired.com/"),
    ("Nature", "nature.com", "https://www.nature.com/"),
    ("ScienceDaily", "sciencedaily.com", "https://www.sciencedaily.com/"),
    ("WHO", "who.int", "https://www.who.int/"),
    ("NASA", "nasa.gov", "https://www.nasa.gov/"),
    ("NOAA", "noaa.gov", "https://www.noaa.gov/"),
    ("Financial Times", "ft.com", "https://www.ft.com/"),
    ("Nikkei Asia", "asia.nikkei.com", "https://asia.nikkei.com/"),
    ("Politico", "politico.com", "https://www.politico.com/"),
    ("The Japan Times", "japantimes.co.jp", "https://www.japantimes.co.jp/"),
)

NEWS_ARTICLE_TITLES = (
    "Global leaders outline fresh climate funding targets",
    "Researchers report progress on safer battery materials",
    "Markets steady as investors weigh central bank signals",
    "New satellite data improves storm forecasting models",
    "Hospitals test faster triage workflows with AI support",
    "European cities expand overnight rail connections",
    "Security teams warn of renewed phishing campaigns",
    "Ocean monitoring project maps warming coastal waters",
    "Startups race to build cheaper home energy storage",
    "Public health agencies update winter virus guidance",
    "Parliament debates stricter rules for political ads",
    "Museums launch shared archive for digital collections",
    "Engineers test low-power chips for edge devices",
    "Farmers adopt sensors to reduce irrigation waste",
    "Space agency schedules next lunar cargo mission",
    "Analysts track shipping delays after port disruption",
    "Universities publish open datasets for cancer research",
    "City planners redesign streets around heat resilience",
    "Court ruling clarifies platform moderation obligations",
    "Japan expands incentives for regional tech investment",
)


def demo_reader_permissions() -> list[str]:
    """Read access for every registry capability named read."""
    perms: list[str] = []
    for service in PLATFORM_SERVICES:
        if "read" in service.capabilities:
            perms.append(permission_key(service.slug, "read"))
    return perms


def demo_writer_permissions() -> list[str]:
    """Read + write on content tools (no superuser)."""
    perms: list[str] = []
    for service in PLATFORM_SERVICES:
        if service.slug not in WRITER_TOOL_SLUGS:
            continue
        for cap in ("read", "write"):
            if cap in service.capabilities:
                perms.append(permission_key(service.slug, cap))
    return perms


def build_random_feedback(count: int, *, seed: int = 42) -> list[Feedback]:
    """Build realistic feedback and curated public review rows."""
    rng = random.Random(seed)  # noqa: S311
    rows: list[Feedback] = []
    for index in range(count):
        author = FEEDBACK_AUTHORS[index % len(FEEDBACK_AUTHORS)]
        handle = author.split()[0].lower()
        is_curated = index < min(4, count)
        status = "read" if is_curated else rng.choice(FEEDBACK_STATUSES)
        rows.append(
            Feedback(
                email=f"{handle}.{index + 1}@example.com",
                author_name=author,
                theme=FEEDBACK_THEMES[index % len(FEEDBACK_THEMES)]
                if is_curated
                else rng.choice(FEEDBACK_THEMES),
                message=FEEDBACK_MESSAGES[index % len(FEEDBACK_MESSAGES)]
                if is_curated
                else rng.choice(FEEDBACK_MESSAGES),
                rating=rng.choice((4, 5, 5, 5)),
                is_public=is_curated,
                status=status,
            ),
        )
    return rows


def build_random_tasks(
    count: int,
    *,
    telegram_user_id: int,
    timezone: str,
    seed: int = 42,
) -> list[Task]:
    """Build tasks spanning the last 30 days and next 7 days."""
    rng = random.Random(seed)  # noqa: S311
    tz = ZoneInfo(timezone)
    now_local = datetime.now(tz)
    start = now_local - timedelta(days=30)
    end = now_local + timedelta(days=7)
    span_seconds = max(int((end - start).total_seconds()), 1)
    statuses = [
        TaskStatus.PENDING,
        TaskStatus.COMPLETED,
        TaskStatus.POSTPONED,
        TaskStatus.NOT_COMPLETED,
        TaskStatus.CANCELLED,
    ]
    rows: list[Task] = []
    for _ in range(count):
        offset = rng.randint(0, span_seconds)
        scheduled = (start + timedelta(seconds=offset)).astimezone(UTC)
        rows.append(
            Task(
                telegram_user_id=telegram_user_id,
                title=rng.choice(TASK_TITLES),
                description=rng.choice([None, "Demo task description"]),
                location=rng.choice([None, "Home", "Office", "Gym"]),
                scheduled_at=scheduled,
                status=rng.choice(statuses),
            ),
        )
    return rows


@dataclass(frozen=True)
class ShortUrlSeed:
    """Payload for creating a demo short URL."""

    original_url: str
    title: str | None
    clicks: int


def build_short_url_seeds(count: int, *, seed: int = 42) -> list[ShortUrlSeed]:
    """Build short URL creation payloads."""
    rng = random.Random(seed)  # noqa: S311
    rows: list[ShortUrlSeed] = []
    for index in range(count):
        base = rng.choice(SHORT_URL_TARGETS)
        rows.append(
            ShortUrlSeed(
                original_url=f"{base}?demo={index + 1}",
                title=f"Demo link {index + 1}",
                clicks=rng.randint(0, 500),
            ),
        )
    return rows


def build_demo_news_sources(count: int = 20) -> list[NewsSource]:
    """Build stable demo news source rows."""
    rows: list[NewsSource] = []
    for name, host, feed_url in NEWS_SOURCE_FIXTURES[:count]:
        rows.append(
            NewsSource(
                name=name,
                feed_url=feed_url,
                host=host,
                category="world",
                region="global",
                enabled=name == "DW",
            )
        )
    return rows


def build_demo_news_articles(
    sources: list[NewsSource], count: int = 20
) -> list[NewsArticle]:
    """Build stable demo news articles for inserted sources."""
    base_time = datetime(2026, 1, 20, 12, tzinfo=UTC)
    rows: list[NewsArticle] = []
    for index, source in enumerate(sources[:count]):
        title = NEWS_ARTICLE_TITLES[index % len(NEWS_ARTICLE_TITLES)]
        published_at = base_time - timedelta(hours=index)
        slug = f"demo-news-{index + 1}"
        rows.append(
            NewsArticle(
                slug=slug,
                status="draft",
                source_id=source.id,
                source_name=source.name,
                source_url=f"{source.feed_url.rstrip('/')}/demo/{slug}",
                source_feed_url=source.feed_url,
                source_published_at=published_at,
                original_title=title,
                title=title,
                summary=(
                    "A concise demo summary for the public news digest, "
                    "with realistic source attribution and publication metadata."
                ),
                bullets=json.dumps(
                    [
                        "Demo article seeded without network access.",
                        "Source and article stay linked through source_id.",
                    ]
                ),
                tags=json.dumps(["world", "tech"] if index % 3 == 0 else ["world"]),
                language="en",
                published_at=None,
                ai_model="demo",
                ai_input_hash=f"demo-news-{index + 1:02d}",
            )
        )
    return rows
