from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.api.v1 import dev as dev_router
from app.api.v1 import health as health_router
from app.api.v1 import privacy as privacy_router
from app.auth import oauth as oauth_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.security import HSTSMiddleware, LeakyBucketRateLimiter
from app.mcp.server import app as mcp_app


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(logging.INFO)
    app = FastAPI(title="BizOps AI API")
    app.include_router(health_router.router)
    app.include_router(privacy_router.router)
    app.include_router(oauth_router.router)
    app.include_router(dev_router.router)
    # Mount MCP routes under / for simplicity
    app.mount("/", mcp_app)

    app.add_middleware(LeakyBucketRateLimiter, rate=60, per_seconds=60)
    if settings.env == "prod":
        app.add_middleware(HSTSMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.app_base_url],
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["*"],
    )

    # OAuth requires server-side session storage for state/nonce
    session_secret = settings.encryption_key or "dev-session-secret"
    app.add_middleware(SessionMiddleware, secret_key=session_secret, same_site="lax")
    return app


app = create_app()
