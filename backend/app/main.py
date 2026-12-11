"""Ponto de entrada da API CIPRI Guard.

Arrancar em desenvolvimento:  uvicorn app.main:app --reload
Documentação interativa:      http://127.0.0.1:8000/docs
"""

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import alerts, assets, audit, auth, dashboard, health, products
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description="Plataforma de segurança para produtos conectados, drones e robôs.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Total-Count"],
    )

    api = APIRouter(prefix="/api/v1")
    for module in (health, auth, assets, alerts, audit, dashboard, products):
        api.include_router(module.router)
    app.include_router(api)
    return app


app = create_app()
