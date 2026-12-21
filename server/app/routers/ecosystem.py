"""Public live ecosystem status proxy endpoint."""

from fastapi import APIRouter, Depends

from app.core.deps import AppSettings
from app.core.rate_limit import rate_limit_api
from app.schemas.ecosystem import EcosystemStatusResponse
from app.services.ecosystem_status import get_ecosystem_status

router = APIRouter(dependencies=[Depends(rate_limit_api)])


@router.get(
    "/ecosystem",
    response_model=EcosystemStatusResponse,
    summary="Live ecosystem service status",
    description=(
        "Sanitized, cached proxy of swarm-board's GET /api/public/status. "
        "Degrades cleanly with available=false when unconfigured or unreachable."
    ),
)
async def ecosystem_status(settings: AppSettings) -> EcosystemStatusResponse:
    return await get_ecosystem_status(settings)
