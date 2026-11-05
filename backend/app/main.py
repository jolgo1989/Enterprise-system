from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin, bi, crm, dashboard, erp, health, me, modules, orders
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(title=settings.app_name)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.include_router(health.router, prefix="/api")
    app.include_router(me.router, prefix="/api")
    app.include_router(modules.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")
    app.include_router(crm.router, prefix="/api")
    app.include_router(erp.router, prefix="/api")
    app.include_router(orders.router, prefix="/api")
    app.include_router(bi.router, prefix="/api")
    app.include_router(dashboard.router, prefix="/api")
    return app


app = create_app()
