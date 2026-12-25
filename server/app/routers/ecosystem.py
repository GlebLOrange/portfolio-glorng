"""Public live ecosystem status and portfolio tools proxy endpoints."""

from fastapi import APIRouter, Depends

from app.core.deps import AppSettings
from app.core.rate_limit import rate_limit_api
from app.schemas.ecosystem import EcosystemStatusResponse, PortfolioToolsResponse
from app.services.ecosystem_status import get_ecosystem_status
from app.services.portfolio_tools import get_portfolio_tools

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


@router.get(
    "/portfolio-tools",
    response_model=PortfolioToolsResponse,
    summary="Public portfolio demo-tools visibility",
    description=(
        "Sanitized, cached proxy of swarm-board's GET /api/public/portfolio-tools. "
        "Fails closed to available=false and surface=resume when unconfigured or "
        "unreachable."
    ),
)
async def portfolio_tools_visibility(
    settings: AppSettings,
) -> PortfolioToolsResponse:
    return await get_portfolio_tools(settings)
