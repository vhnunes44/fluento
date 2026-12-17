"""Ponto de entrada FastAPI do Language Studio."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import sessions, system
from app.application.container import Container, build_container
from app.config.settings import REPO_ROOT, Settings, get_settings
from app.infrastructure.logging import configure_logging
from app.infrastructure.seed import seed_defaults

log = logging.getLogger("language_studio")


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        c = app.state.container
        from app.infrastructure.migrate import upgrade_to_head

        upgrade_to_head(c.db.url)
        with c.db.SessionLocal() as db:
            seed_defaults(db)
        log.info("Language Studio pronto em http://%s:%s", settings.host, settings.port)
        yield

    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
    app.state.container = container or build_container(settings)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(system.router)
    app.include_router(sessions.router)

    dist = REPO_ROOT / "frontend" / "dist"
    if Path(dist, "index.html").exists():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app


app = create_app()
