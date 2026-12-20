"""Schemas for the admin maintenance endpoints."""

from typing import Literal

from pydantic import BaseModel, Field

MaintenanceStatus = Literal["idle", "running", "ok", "failed"]
MaintenanceJob = Literal["backup", "stale", "sync", "cleanup", "seed"]
MaintenanceJobOutcomeStatus = Literal["ok", "failed"]


class MaintenanceJobOutcome(BaseModel):
    """Last finished outcome for one maintenance job."""

    status: MaintenanceJobOutcomeStatus
    detail: str = ""
    report: str = ""


class MaintenanceStatusResponse(BaseModel):
    """Public site key plus run status for the admin panel."""

    site_key: str = ""
    enabled: bool = False
    host_jobs_ready: bool = False
    status: MaintenanceStatus = "idle"
    detail: str = ""
    job: str = ""
    report: str = ""
    last_outcomes: dict[str, MaintenanceJobOutcome] = Field(default_factory=dict)


class MaintenanceRunRequest(BaseModel):
    """Turnstile token and which maintenance job to run."""

    turnstile_token: str = Field(min_length=1, max_length=2048)
    job: MaintenanceJob


class MaintenanceRunResponse(BaseModel):
    """Accepted run acknowledgement."""

    status: MaintenanceStatus
    detail: str = ""
    job: str = ""
    report: str = ""
    last_outcomes: dict[str, MaintenanceJobOutcome] = Field(default_factory=dict)
