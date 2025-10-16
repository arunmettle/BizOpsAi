from __future__ import annotations

from typing import Any
import logging

import httpx
from sqlalchemy import select

from app.auth.tokens import decrypt_token
from app.data.models import Connection
from app.data.repository import session_scope

logger = logging.getLogger(__name__)


class SheetsClient:
    def __init__(self, access_token: str) -> None:
        self._client = httpx.AsyncClient(
            base_url="https://sheets.googleapis.com/v4/",
            headers={"Authorization": f"Bearer {access_token}"},
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def fetch_sheet(self, spreadsheet_id: str, range_: str) -> dict[str, Any]:
        resp = await self._client.get(f"spreadsheets/{spreadsheet_id}/values/{range_}", timeout=30)
        resp.raise_for_status()
        return resp.json()

    async def get_metadata(self, spreadsheet_id: str) -> dict[str, Any]:
        resp = await self._client.get(
            f"spreadsheets/{spreadsheet_id}",
            params={"fields": "sheets(properties(title,gridProperties))"},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()


async def make_sheets_client(tenant_id: int) -> SheetsClient | None:
    """Build a SheetsClient from a stored Google OAuth connection.

    Returns None if no Google connection is linked for the tenant.
    """
    async with session_scope() as s:
        res = await s.execute(
            select(Connection).where(Connection.tenant_id == tenant_id, Connection.provider == "google")
        )
        conn: Connection | None = res.scalar_one_or_none()
        if not conn:
            logger.info("No stored Google connection for tenant_id=%s", tenant_id)
            return None
        token = decrypt_token(conn.access_token_enc)
        return SheetsClient(token)
