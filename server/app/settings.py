import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import quote, urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import (
    BaseSettings,
    NoDecode,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from pydantic_settings.sources import DotEnvSettingsSource

_WEAK_SECRET_MARKERS = ("do-not-use", "changeme", "replace-with", "secret")

_override_env_file: Path | None = None


def _repo_root() -> Path:
    """Repository root (parent of server/)."""
    return Path(__file__).resolve().parents[2]


def _env_file_path() -> Path:
    """Resolve the single .env file used for all Settings fields."""
    if _override_env_file is not None:
        return _override_env_file
    bootstrap = os.environ.get("GLORNG_ENV_FILE")
    if bootstrap:
        return Path(bootstrap).resolve()
    return _repo_root() / ".env"


def is_deployed_env(app_env: str) -> bool:
    """True for production and staging (same secret hardening / Secure cookies)."""
    return app_env in {"production", "staging"}


def _validate_production_password(name: str, value: str, *, min_len: int) -> None:
    if len(value) < min_len or any(m in value.lower() for m in _WEAK_SECRET_MARKERS):
        msg = f"{name} is too weak for production/staging; use {min_len}+ chars"
        raise ValueError(msg)


def _password_from_redis_url(url: str) -> str:
    return urlparse(url).password or ""


_COMPOSE_MONGO_HOST = "mongodb"
_COMPOSE_MONGO_PORT = 27017
_HOST_MONGO_HOST = "127.0.0.1"
_HOST_MONGO_PORT = 27017
_COMPOSE_REDIS_HOST = "redis"
_COMPOSE_REDIS_PORT = 6379
_HOST_REDIS_HOST = "127.0.0.1"
_HOST_REDIS_PORT = 6379


def _scrub_url_credentials(url: str) -> str:
    """Remove userinfo from a URL so host and port can be parsed safely."""
    if "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    if "@" in rest:
        rest = rest.rsplit("@", 1)[1]
    return f"{scheme}://{rest}"


def _build_mongodb_url(
    template: str,
    *,
    user: str,
    password: str,
    database: str,
) -> str:
    """Build a MongoDB URI with URL-encoded credentials."""
    normalized = template
    for token, placeholder in {
        "${MONGODB_USER}": "u",
        "${MONGODB_PASSWORD}": "p",
        "${MONGODB_DB}": database,
    }.items():
        normalized = normalized.replace(token, placeholder)

    parsed = urlparse(_scrub_url_credentials(normalized))
    host = parsed.hostname or _COMPOSE_MONGO_HOST
    port = parsed.port or _COMPOSE_MONGO_PORT
    query = f"?{parsed.query}" if parsed.query else ""
    auth = f"{quote(user, safe='')}:{quote(password, safe='')}@"
    return f"mongodb://{auth}{host}:{port}/{database}{query}"


def _resolve_mongodb_url(url: str) -> str:
    """Map Docker Compose MongoDB host to localhost when running on the host."""
    if Path("/.dockerenv").exists():
        return url
    parsed = urlparse(url)
    port = parsed.port or _COMPOSE_MONGO_PORT
    if parsed.hostname == _COMPOSE_MONGO_HOST and port == _COMPOSE_MONGO_PORT:
        auth = ""
        if parsed.username:
            auth = parsed.username
            if parsed.password is not None:
                auth = f"{auth}:{parsed.password}"
            auth = f"{auth}@"
        netloc = f"{auth}{_HOST_MONGO_HOST}:{_HOST_MONGO_PORT}"
        return parsed._replace(netloc=netloc).geturl()
    return url


def _resolve_redis_url(url: str) -> str:
    """Map Docker Compose Redis host to localhost when running on the host."""
    if Path("/.dockerenv").exists():
        return url
    parsed = urlparse(url)
    port = parsed.port or _COMPOSE_REDIS_PORT
    if parsed.hostname != _COMPOSE_REDIS_HOST or port != _COMPOSE_REDIS_PORT:
        return url
    auth = ""
    if parsed.username or parsed.password is not None:
        user = parsed.username or ""
        password = parsed.password or ""
        auth = f"{user}:{password}@"
    netloc = f"{auth}{_HOST_REDIS_HOST}:{_HOST_REDIS_PORT}"
    return parsed._replace(netloc=netloc).geturl()


def _parse_env_list(value: Any) -> list[str]:
    """Parse list settings from env: JSON array or comma-separated string."""
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return []
        if stripped.startswith("["):
            parsed = json.loads(stripped)
            if not isinstance(parsed, list):
                msg = "Expected a JSON array"
                raise TypeError(msg)
            return [str(item).strip() for item in parsed if str(item).strip()]
        return [part.strip() for part in stripped.split(",") if part.strip()]
    return [str(value).strip()]


def _parse_env_dict(value: Any) -> dict[str, str]:
    """Parse dict settings from env: JSON object only."""
    if value is None or value == "":
        return {}
    if isinstance(value, dict):
        return {str(k): str(v) for k, v in value.items()}
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return {}
        parsed = json.loads(stripped)
        if not isinstance(parsed, dict):
            msg = "Expected a JSON object"
            raise TypeError(msg)
        return {str(k): str(v) for k, v in parsed.items()}
    msg = "Expected a JSON object or dict"
    raise TypeError(msg)


class Settings(BaseSettings):
    """Application settings from process env, optional secrets dir, then .env."""

    model_config = SettingsConfigDict(extra="ignore")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        del dotenv_settings
        # Process env / Docker secrets win over dotenv so containers need not
        # mount a mega-.env for every override (dotenv still covers local/dev).
        return (
            init_settings,
            env_settings,
            file_secret_settings,
            DotEnvSettingsSource(
                settings_cls,
                env_file=_env_file_path(),
                env_file_encoding="utf-8",
            ),
        )

    @field_validator("GITHUB_ALLOWED_USERS", "CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_list_fields(cls, value: Any) -> list[str]:
        return _parse_env_list(value)

    @field_validator("WEBHOOK_SECRETS", mode="before")
    @classmethod
    def _parse_webhook_secrets(cls, value: Any) -> dict[str, str]:
        return _parse_env_dict(value)

    @field_validator("GROQ_API_KEY", mode="before")
    @classmethod
    def _strip_groq_api_key(cls, value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip()

    @model_validator(mode="after")
    def _check_production_secrets(self) -> Settings:
        if is_deployed_env(self.APP_ENV) and (
            len(self.JWT_SECRET) < 32
            or any(m in self.JWT_SECRET.lower() for m in _WEAK_SECRET_MARKERS)
        ):
            msg = "JWT_SECRET is too weak for production/staging; use 32+ chars"
            raise ValueError(msg)
        if is_deployed_env(self.APP_ENV):
            fernet = self.FERNET_SECRET.strip()
            if len(fernet) < 32 or any(
                m in fernet.lower() for m in _WEAK_SECRET_MARKERS
            ):
                msg = "FERNET_SECRET is too weak for production/staging; use 32+ chars"
                raise ValueError(msg)
            if fernet == self.JWT_SECRET:
                msg = "FERNET_SECRET must differ from JWT_SECRET in production/staging"
                raise ValueError(msg)
        # Credentials are always enabled in CORSMiddleware; never allow "*".
        if any(origin.strip() == "*" for origin in self.CORS_ORIGINS):
            msg = "CORS_ORIGINS cannot include '*' when allow_credentials is enabled"
            raise ValueError(msg)
        if is_deployed_env(self.APP_ENV) and self.LOG_REQUEST_BODIES:
            msg = "LOG_REQUEST_BODIES must be false in production/staging"
            raise ValueError(msg)
        if (
            is_deployed_env(self.APP_ENV)
            and self.UNTRUSTED_URL_TOOLS_ENABLED
            and not self.UNTRUSTED_URL_TOOLS_EGRESS_ISOLATED
        ):
            msg = (
                "UNTRUSTED_URL_TOOLS_ENABLED requires "
                "UNTRUSTED_URL_TOOLS_EGRESS_ISOLATED=true in production/staging"
            )
            raise ValueError(msg)
        if (
            is_deployed_env(self.APP_ENV)
            and self.TELEGRAM_BOT_TO_DO_TOKEN
            and not self.TELEGRAM_ALLOWED_USER_ID
        ):
            msg = (
                "TELEGRAM_ALLOWED_USER_ID must be set when "
                "TELEGRAM_BOT_TO_DO_TOKEN is configured in production/staging"
            )
            raise ValueError(msg)
        if is_deployed_env(self.APP_ENV):
            _validate_production_password(
                "REDIS_PASSWORD",
                _password_from_redis_url(self.REDIS_URL),
                min_len=16,
            )
            if self.enable_mongodb():
                _validate_production_password(
                    "MONGODB_PASSWORD",
                    self.MONGODB_PASSWORD,
                    min_len=16,
                )
        return self

    # Database backends
    ENABLE_MONGODB: bool
    PRIMARY_DATABASE: Literal["mongodb"]
    RUN_MIGRATIONS: bool
    RUN_SEED: bool

    @model_validator(mode="after")
    def _validate_database_backends(self) -> Settings:
        if self.enable_mongodb() and not self.MONGODB_URL.strip():
            msg = "MONGODB_URL is required when ENABLE_MONGODB is true"
            raise ValueError(msg)
        if self.APP_ENV in {"production", "staging"} and not self.enable_mongodb():
            msg = "MongoDB must be enabled in production and staging"
            raise ValueError(msg)
        return self

    def enable_mongodb(self) -> bool:
        return self.ENABLE_MONGODB

    # MongoDB (primary document store)
    MONGODB_USER: str
    MONGODB_PASSWORD: str
    MONGODB_DB: str
    MONGODB_URL: str
    # Motor pool defaults sized for local lite: API + bot
    # against ~512MB Mongo (~2x (maxPoolSize+2) sockets worst case).
    MONGODB_MAX_POOL_SIZE: int = 10
    MONGODB_MIN_POOL_SIZE: int = 0
    MONGODB_MAX_IDLE_TIME_MS: int = 60_000
    MONGODB_WAIT_QUEUE_TIMEOUT_MS: int = 5_000
    MONGODB_CONNECT_TIMEOUT_MS: int = 10_000
    MONGODB_SERVER_SELECTION_TIMEOUT_MS: int = 5_000

    def mongodb_client_kwargs(self) -> dict[str, int]:
        """Keyword args for AsyncIOMotorClient pool/timeouts."""
        return {
            "maxPoolSize": self.MONGODB_MAX_POOL_SIZE,
            "minPoolSize": self.MONGODB_MIN_POOL_SIZE,
            "maxIdleTimeMS": self.MONGODB_MAX_IDLE_TIME_MS,
            "waitQueueTimeoutMS": self.MONGODB_WAIT_QUEUE_TIMEOUT_MS,
            "connectTimeoutMS": self.MONGODB_CONNECT_TIMEOUT_MS,
            "serverSelectionTimeoutMS": self.MONGODB_SERVER_SELECTION_TIMEOUT_MS,
        }

    @model_validator(mode="after")
    def _normalize_mongodb_url(self) -> Settings:
        if not self.MONGODB_URL:
            return self

        if self.MONGODB_USER and self.MONGODB_PASSWORD:
            url = _build_mongodb_url(
                self.MONGODB_URL,
                user=self.MONGODB_USER,
                password=self.MONGODB_PASSWORD,
                database=self.MONGODB_DB,
            )
        else:
            url = self.MONGODB_URL
            for token, value in {
                "${MONGODB_USER}": quote(self.MONGODB_USER, safe=""),
                "${MONGODB_PASSWORD}": quote(self.MONGODB_PASSWORD, safe=""),
                "${MONGODB_DB}": self.MONGODB_DB,
            }.items():
                url = url.replace(token, value)

        self.MONGODB_URL = _resolve_mongodb_url(url)
        return self

    def mongodb_enabled(self) -> bool:
        """Whether a MongoDB URL is configured."""
        return bool(self.MONGODB_URL.strip())

    # Redis
    REDIS_URL: str
    # Optional dedicated cache Redis (allkeys-lru). Empty = share REDIS_URL.
    REDIS_CACHE_URL: str = ""

    @model_validator(mode="after")
    def _normalize_redis_url(self) -> Settings:
        if self.REDIS_URL:
            self.REDIS_URL = _resolve_redis_url(self.REDIS_URL)
        if self.REDIS_CACHE_URL:
            self.REDIS_CACHE_URL = _resolve_redis_url(self.REDIS_CACHE_URL)
        return self

    # JWT
    JWT_SECRET: str
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int
    JWT_ALGORITHM: Literal[
        "HS256",
        "HS384",
        "HS512",
        "RS256",
        "RS384",
        "RS512",
        "ES256",
        "ES384",
        "ES512",
    ]
    # Symmetric encryption for OAuth tokens at rest (falls back to JWT_SECRET)
    FERNET_SECRET: str = ""

    def resolved_fernet_secret(self) -> str:
        """Return FERNET_SECRET, or JWT_SECRET with a one-time deprecation warning."""
        secret = self.FERNET_SECRET.strip()
        if secret:
            return secret
        _warn_fernet_fallback()
        return self.JWT_SECRET

    # Auth
    ALLOWED_EMAIL: str

    # Email
    EMAIL_BACKEND: str
    SMTP_HOST: str
    SMTP_PORT: int
    SMTP_USER: str
    SMTP_PASSWORD: str
    SMTP_FROM: str

    # Sentry (opt-in in development/test; DSN-gated in staging/production)
    SENTRY_ENABLED: bool
    SERVER_SENTRY_DSN: str
    SERVER_SENTRY_RELEASE: str

    def sentry_enabled(self) -> bool:
        """Whether server/worker Sentry should initialize.

        Requires a DSN. In development/test, also requires SENTRY_ENABLED=true.
        Staging/production enable whenever a DSN is set.
        """
        if not self.SERVER_SENTRY_DSN:
            return False
        if self.APP_ENV in {"development", "test"}:
            return self.SENTRY_ENABLED
        return True

    # Telegram Bot
    TELEGRAM_BOT_TO_DO_TOKEN: str
    TELEGRAM_BOT_CHAT_TOKEN: str
    TELEGRAM_ALLOWED_USER_ID: int
    TIMEZONE: str
    EXPENSE_DEFAULT_CURRENCY: str

    # Google Calendar
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    GOOGLE_REDIRECT_URI: str

    # GitHub OAuth
    GITHUB_CLIENT_ID: str
    GITHUB_CLIENT_SECRET: str
    GITHUB_REDIRECT_URI: str
    GITHUB_ALLOWED_USERS: Annotated[list[str], NoDecode]
    GITHUB_PUBLIC_USERNAME: str

    # Swarm Board live ecosystem status (sanitized public endpoint)
    SWARM_BOARD_STATUS_URL: str = ""
    SWARM_BOARD_STATUS_TTL_SECONDS: int = 15
    SWARM_BOARD_STATUS_TIMEOUT_SECONDS: float = 2.0

    # Swarm Board portfolio demo-tools visibility (sanitized public endpoint)
    SWARM_BOARD_TOOLS_URL: str = ""
    SWARM_BOARD_TOOLS_TTL_SECONDS: int = 30
    SWARM_BOARD_TOOLS_TIMEOUT_SECONDS: float = 2.0

    # Swarm Board push telemetry ingest (app logs + audit events)
    SWARM_BOARD_INGEST_URL: str = ""
    SWARM_BOARD_INGEST_TOKEN: str = ""
    SWARM_BOARD_INGEST_SERVICE_ID: str = "portfolio-glorng"
    SWARM_BOARD_INGEST_TIMEOUT_SECONDS: float = 2.5

    # Donations
    STRIPE_LINK: str = ""
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    STRIPE_DONATION_AMOUNT_CENTS: int = 500
    STRIPE_DONATION_CURRENCY: str = "usd"
    STRIPE_CHECKOUT_SUCCESS_URL: str = ""
    STRIPE_CHECKOUT_CANCEL_URL: str = ""
    PAYPAL_DONATION_LINK: str = ""
    PATREON_LINK: str = ""
    TELEGRAM_LINK: str = ""
    CRYPTO_BTC_ADDRESS: str = ""
    CRYPTO_ETH_ADDRESS: str = ""

    # Inbound webhooks (slug → HMAC secret)
    WEBHOOK_SECRETS: Annotated[dict[str, str], NoDecode]

    # Groq API
    GROQ_API_KEY: str = ""
    GROQ_CHAT_MODEL: str = "openai/gpt-oss-120b"
    GROQ_API_BASE_URL: str = "https://api.groq.com/openai/v1"
    AI_CHAT_ENABLED: bool
    AI_SEARCH_ENABLED: bool
    # Ledger + public expense calculator (opt-in; off until re-enabled)
    EXPENSES_ENABLED: bool = False
    # file-share, outbound health-checker (opt-in; off on public deploys)
    UNTRUSTED_URL_TOOLS_ENABLED: bool = False
    # Operator acknowledgement that untrusted tools run with isolated egress.
    UNTRUSTED_URL_TOOLS_EGRESS_ISOLATED: bool = False

    # Cloudflare Turnstile (public site key; secret stays on the server)
    TURNSTILE_SITE_KEY: str = ""
    TURNSTILE_SECRET_KEY: str = ""
    # Host-only backup/stale script (ultra-lite / host API; off in Docker API)
    DB_MAINTENANCE_ENABLED: bool = False
    DB_MAINTENANCE_SCRIPT: str = ""
    # Allow admin seed job in production (default: only non-production)
    MAINTENANCE_SEED_ENABLED: bool = False

    def turnstile_configured(self) -> bool:
        """Whether both Turnstile keys are set."""
        return bool(
            self.TURNSTILE_SITE_KEY.strip() and self.TURNSTILE_SECRET_KEY.strip()
        )

    def db_maintenance_ready(self) -> bool:
        """Whether backup/stale host-script jobs may spawn."""
        return (
            self.DB_MAINTENANCE_ENABLED
            and bool(self.DB_MAINTENANCE_SCRIPT.strip())
            and self.turnstile_configured()
        )

    # Curated news
    NEWS_INGEST_ENABLED: bool = False
    NEWS_SOURCES_JSON: str = "[]"
    NEWS_INGEST_MAX_ITEMS_PER_RUN: int = 10
    NEWS_TELEGRAM_BOT_TOKEN: str = ""
    NEWS_TELEGRAM_CHANNEL_ID: str = ""

    # Task intake (Telegram AI)
    TASK_INTAKE_AI_ENABLED: bool
    TASK_INTAKE_CONFIDENCE_THRESHOLD: float

    # CORS
    CORS_ORIGINS: Annotated[list[str], NoDecode]

    # Seed / E2E
    SEED_PASSWORD: str
    E2E_EMAIL: str
    E2E_PASSWORD: str

    # App
    APP_ENV: str
    PUBLIC_SURFACE: str = ""
    LOG_LEVEL: str = "INFO"
    LOG_REQUESTS: bool
    LOG_REQUEST_BODIES: bool
    APP_LOG_PERSIST_ENABLED: bool
    APP_LOG_PERSIST_MIN_LEVEL: str
    APP_LOG_RETENTION_DAYS: int
    APP_NAME: str
    BASE_URL: str
    MEDIA_DIR: str

    # Weather
    WEATHER_DEFAULT_QUERY: str

    def is_resume_surface(self) -> bool:
        """Whether public SEO surface is restricted to the CV-only cut."""
        return self.PUBLIC_SURFACE.strip().lower() == "resume"

    def is_managed_surface(self) -> bool:
        """Whether public tool exposure is governed dynamically via swarm-board."""
        return self.PUBLIC_SURFACE.strip().lower() == "managed"

    def swarm_board_ingest_enabled(self) -> bool:
        """Whether push telemetry to swarm-board (/api/ingest/*) is configured."""
        return bool(
            self.SWARM_BOARD_INGEST_URL.strip()
            and self.SWARM_BOARD_INGEST_TOKEN.strip()
        )

    def stripe_checkout_enabled(self) -> bool:
        """Whether Stripe Checkout sessions can be created."""
        return bool(self.STRIPE_SECRET_KEY)

    def stripe_webhook_enabled(self) -> bool:
        """Whether Stripe webhook signature verification is configured."""
        return bool(self.STRIPE_WEBHOOK_SECRET)

    def github_public_username(self) -> str | None:
        """Public GitHub username for portfolio repo listing."""
        if self.GITHUB_PUBLIC_USERNAME.strip():
            return self.GITHUB_PUBLIC_USERNAME.strip()
        if self.GITHUB_ALLOWED_USERS:
            return self.GITHUB_ALLOWED_USERS[0]
        return None


def load_settings_from(env_file: Path) -> Settings:
    """Load Settings from a specific .env file (tests and tooling)."""
    global _override_env_file
    get_settings.cache_clear()
    previous = _override_env_file
    _override_env_file = env_file.resolve()
    try:
        return Settings()
    finally:
        _override_env_file = previous
        get_settings.cache_clear()


@lru_cache
def get_settings() -> Settings:
    return Settings()


_FERNET_FALLBACK_WARNED = False


def _warn_fernet_fallback() -> None:
    global _FERNET_FALLBACK_WARNED
    if _FERNET_FALLBACK_WARNED:
        return
    _FERNET_FALLBACK_WARNED = True
    import logging

    logging.getLogger("app.settings").warning(
        "FERNET_SECRET unset; falling back to JWT_SECRET "
        "(set a dedicated FERNET_SECRET to separate encryption from JWT signing)"
    )
