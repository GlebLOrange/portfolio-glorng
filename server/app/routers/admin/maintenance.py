"""Superuser-only multi-job maintenance trigger with Turnstile gate."""

from fastapi import APIRouter, Depends, Request, status

from app.core.deps import AdminUser, AppSettings
from app.core.rate_limit import rate_limit_admin
from app.db.deps import DbRegistry
from app.schemas.maintenance import (
    MaintenanceRunRequest,
    MaintenanceRunResponse,
    MaintenanceStatusResponse,
)
from app.services.maintenance import (
    get_maintenance_snapshot,
    start_maintenance,
    verify_turnstile_token,
)

router = APIRouter(dependencies=[Depends(rate_limit_admin)])


@router.get(
    "",
    response_model=MaintenanceStatusResponse,
    summary="Get maintenance status",
)
async def get_maintenance_status(
    _admin: AdminUser,
    settings: AppSettings,
) -> MaintenanceStatusResponse:
    snap = await get_maintenance_snapshot()
    return MaintenanceStatusResponse(
        site_key=settings.TURNSTILE_SITE_KEY.strip(),
        enabled=settings.turnstile_configured(),
        host_jobs_ready=settings.db_maintenance_ready(),
        status=snap.status,
        detail=snap.detail,
        job=snap.job,
        report=snap.report,
        last_outcomes=snap.last_outcomes,
    )


@router.post(
    "/run",
    response_model=MaintenanceRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a maintenance job",
)
async def run_maintenance(
    body: MaintenanceRunRequest,
    request: Request,
    admin: AdminUser,
    settings: AppSettings,
    registry: DbRegistry,
) -> MaintenanceRunResponse:
    client_ip = request.client.host if request.client else None
    await verify_turnstile_token(
        settings,
        body.turnstile_token,
        remote_ip=client_ip,
    )
    snap = await start_maintenance(
        settings,
        body.job,
        registry=registry,
        actor_id=admin.id,
    )
    return MaintenanceRunResponse(
        status=snap.status,
        detail=snap.detail,
        job=snap.job,
        report=snap.report,
        last_outcomes=snap.last_outcomes,
    )
