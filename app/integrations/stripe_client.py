from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

import httpx
from tenacity import after_log, retry, retry_if_exception_type, stop_after_attempt, wait_exponential

import logging

from app.core.config import get_settings
from app.auth.tokens import decrypt_token
from app.data.models import Connection
from app.data.repository import session_scope
from sqlalchemy import select

logger = logging.getLogger(__name__)


class StripeClient:
    def __init__(self, access_token: str) -> None:
        self._access_token = access_token
        self._client = httpx.AsyncClient(base_url="https://api.stripe.com", headers={"Authorization": f"Bearer {access_token}"})

    async def close(self) -> None:
        await self._client.aclose()

    @retry(
        reraise=True,
        retry=retry_if_exception_type(httpx.HTTPError),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        stop=stop_after_attempt(4),
        after=after_log(logger, logging.WARNING),
    )
    async def list_payments(self, from_date: date, to_date: date) -> list[dict[str, Any]]:
        gte = int(datetime(from_date.year, from_date.month, from_date.day, tzinfo=timezone.utc).timestamp())
        lte = int(datetime(to_date.year, to_date.month, to_date.day, 23, 59, 59, tzinfo=timezone.utc).timestamp())
        params = {"created[gte]": gte, "created[lte]": lte}
        resp = await self._client.get("/v1/charges", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", [])

    @retry(
        reraise=True,
        retry=retry_if_exception_type(httpx.HTTPError),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        stop=stop_after_attempt(4),
        after=after_log(logger, logging.WARNING),
    )
    async def list_invoices(self, status: str | None = None, due_date_lte: date | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if status:
            params["status"] = status
        if due_date_lte:
            params["due_date[lte]"] = int(
                datetime(due_date_lte.year, due_date_lte.month, due_date_lte.day, tzinfo=timezone.utc).timestamp()
            )
        logger.info("Stripe GET /v1/invoices params=%s", params)
        resp = await self._client.get("/v1/invoices", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("data", [])
        logger.info("Stripe /v1/invoices returned count=%d has_more=%s", len(items), data.get("has_more"))
        return items


async def make_stripe_client(tenant_id: int) -> StripeClient | None:
    """Build a StripeClient from STRIPE_API_KEY or a stored Stripe connection.

    - Uses STRIPE_API_KEY if present (suitable for read-only server-side access).
    - Otherwise looks up a 'stripe' Connection for the tenant and decrypts access_token.
    Returns None if neither is available.
    """
    settings = get_settings()
    if settings.stripe_api_key:
        logger.info("Using STRIPE_API_KEY for tenant_id=%s", tenant_id)
        return StripeClient(settings.stripe_api_key)
    # Fallback to stored connection
    async with session_scope() as s:
        res = await s.execute(select(Connection).where(Connection.tenant_id == tenant_id, Connection.provider == "stripe"))
        conn: Connection | None = res.scalar_one_or_none()
        if not conn:
            logger.info("No stored Stripe connection for tenant_id=%s", tenant_id)
            return None
        token = decrypt_token(conn.access_token_enc)
        logger.info("Using stored Stripe connection for tenant_id=%s", tenant_id)
        return StripeClient(token)
