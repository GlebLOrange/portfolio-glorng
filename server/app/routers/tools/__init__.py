from fastapi import APIRouter

from app.routers.tools import (
    admin_search,
    app_logs,
    audit,
    calculator,
    news,
    password_generator,
    qr_generator,
    urlshortener,
)

tools_router = APIRouter(prefix="/tools")

for router_module in (
    admin_search,
    app_logs,
    audit,
    calculator,
    news,
    password_generator,
    qr_generator,
    urlshortener,
):
    tools_router.include_router(router_module.router)
