from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth.tokens import encrypt_token
from app.core.config import get_settings
from app.data.models import Connection
from app.data.repository import session_scope
from sqlalchemy import select

router = APIRouter(prefix="/v1/auth", tags=["auth"])


def _oauth() -> OAuth:
    settings = get_settings()
    oauth = OAuth()
    if settings.stripe_client_id and settings.stripe_client_secret:
        oauth.register(
            name="stripe",
            client_id=settings.stripe_client_id,
            client_secret=settings.stripe_client_secret,
            api_base_url="https://api.stripe.com/",
            access_token_url="https://connect.stripe.com/oauth/token",
            authorize_url="https://connect.stripe.com/oauth/authorize",
            client_kwargs={"scope": "read_only"},
        )
    if settings.google_client_id and settings.google_client_secret:
        oauth.register(
            name="google",
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_kwargs={"scope": "https://www.googleapis.com/auth/spreadsheets.readonly"},
        )
    return oauth


@router.get("/{provider}/start")
async def auth_start(provider: str, request: Request) -> Any:
    oauth = _oauth()
    client = oauth.create_client(provider)
    if client is None:
        raise HTTPException(status_code=404, detail="Provider not configured")
    settings = get_settings()
    redirect_uri = settings.oauth_redirect_url
    return await client.authorize_redirect(request, redirect_uri)


@router.get("/{provider}/callback")
async def auth_callback(provider: str, request: Request, tenant_id: int = 1) -> dict[str, Any]:
    oauth = _oauth()
    client = oauth.create_client(provider)
    if client is None:
        raise HTTPException(status_code=404, detail="Provider not configured")
    token = await client.authorize_access_token(request)
    access_token = token.get("access_token", "")
    refresh_token = token.get("refresh_token")
    expires_in = token.get("expires_in")
    expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in or 3600))
    async with session_scope() as s:
        res = await s.execute(
            select(Connection).where(Connection.tenant_id == tenant_id, Connection.provider == provider)
        )
        existing: Connection | None = res.scalar_one_or_none()
        if existing:
            existing.scopes = token.get("scope", existing.scopes or "")
            existing.access_token_enc = encrypt_token(access_token)
            existing.refresh_token_enc = encrypt_token(refresh_token) if refresh_token else None
            existing.expires_at = expires_at
        else:
            conn = Connection(
                tenant_id=tenant_id,
                provider=provider,
                scopes=token.get("scope", ""),
                access_token_enc=encrypt_token(access_token),
                refresh_token_enc=encrypt_token(refresh_token) if refresh_token else None,
                expires_at=expires_at,
            )
            s.add(conn)
    return {"status": "linked", "provider": provider}
