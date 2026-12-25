"""Sanitized ecosystem status schemas proxied from swarm-board."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EcosystemServiceStatus(BaseModel):
    """Allow-listed public service state returned by swarm-board."""

    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    desired: Literal["running", "stopped"]
    probe: Literal["up", "down", "unknown"]
    sync: Literal["synced", "syncing", "error", "unknown"]


class EcosystemStatusCounts(BaseModel):
    """Aggregate probe and sync counters."""

    model_config = ConfigDict(extra="ignore")

    up: int = 0
    down: int = 0
    unknown: int = 0
    syncing: int = 0
    error: int = 0


class EcosystemStatusResponse(BaseModel):
    """Public response for GET /api/status/ecosystem."""

    model_config = ConfigDict(extra="ignore")

    available: bool
    at: str | None = None
    service_count: int = 0
    counts: EcosystemStatusCounts = Field(default_factory=EcosystemStatusCounts)
    services: list[EcosystemServiceStatus] = Field(default_factory=list)


PortfolioSurfaceMode = Literal["resume", "showcase"]
PortfolioToolCategory = Literal["utility", "demo", "showcase"]


class PortfolioToolItem(BaseModel):
    """Allow-listed public demo tool entry returned by swarm-board."""

    model_config = ConfigDict(extra="ignore")

    slug: str = Field(pattern=r"^[a-z][a-z0-9-]*$", min_length=2, max_length=64)
    name: str = Field(min_length=1, max_length=120)
    category: PortfolioToolCategory
    enabled: bool = False
    requires_auth: bool = False


class PortfolioToolsResponse(BaseModel):
    """Public response for GET /api/status/portfolio-tools."""

    model_config = ConfigDict(extra="ignore")

    available: bool
    surface: PortfolioSurfaceMode = "resume"
    tools: list[PortfolioToolItem] = Field(default_factory=list)
