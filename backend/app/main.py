from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin, bi, crm, dashboard, erp, health, me, modules, orders
from app.core.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    settings.validate_for_environment()

    # In production the interactive docs and the schema are not published.
    hide_docs = settings.is_production
    app = FastAPI(
        title=settings.app_name,
        docs_url=None if hide_docs else "/docs",
        redoc_url=None if hide_docs else "/redoc",
        openapi_url=None if hide_docs else "/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        # Every answer can hold private business data: browsers and proxies must not keep it.
        response.headers["Cache-Control"] = "no-store"
        return response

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
