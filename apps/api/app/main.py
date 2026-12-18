from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import destinations, districts, geocode, guides, search


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, version=settings.version)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(destinations.router)
    app.include_router(districts.router)
    app.include_router(guides.router)
    app.include_router(search.router)
    app.include_router(geocode.router)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "p7-api",
            "version": settings.version,
            "environment": settings.environment,
        }

    @app.get("/api/v1/health", tags=["meta"])
    async def health_v1() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
