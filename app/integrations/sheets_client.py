from __future__ import annotations

from typing import Any

import httpx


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

