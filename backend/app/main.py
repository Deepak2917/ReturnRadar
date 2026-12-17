"""FastAPI application entrypoint for ReturnRadar."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.routes.core import router as core_router
from app.routes.intelligence import router as intelligence_router
from app.services.seed_service import ensure_preferences, seed_demo_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        ensure_preferences(db)
        seed_demo_data(db, reset_existing_demo=False)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ReturnRadar API",
        description="Multilingual Consumer Purchase Protection & Policy Intelligence Platform powered by BharatGen Param 2 Embedding.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    app.include_router(core_router)
    app.include_router(intelligence_router)
    return app


app = create_app()
