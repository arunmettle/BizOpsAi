from __future__ import annotations

from datetime import date
from typing import Any

import httpx


class TrelloClient:
    def __init__(self, key: str, token: str) -> None:
        self._client = httpx.AsyncClient(base_url="https://api.trello.com/1/")
        self._key = key
        self._token = token

    async def close(self) -> None:
        await self._client.aclose()

    async def create_card(self, list_id: str, title: str, due: date | None) -> dict[str, Any]:
        params: dict[str, Any] = {"idList": list_id, "name": title, "key": self._key, "token": self._token}
        if due:
            params["due"] = due.isoformat()
        resp = await self._client.post("cards", params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()

