from __future__ import annotations

import hashlib
from datetime import date

from app.integrations.trello_client import TrelloClient


def _task_hash(tenant_id: int, title: str, due: date | None) -> str:
    base = f"{tenant_id}|{title}|{due.isoformat() if due else ''}"
    return hashlib.sha256(base.encode()).hexdigest()


async def create_trello_task(tenant_id: int, list_id: str, title: str, due: date | None, key: str, token: str) -> dict:
    task_id = _task_hash(tenant_id, title, due)
    client = TrelloClient(key=key, token=token)
    try:
        card = await client.create_card(list_id=list_id, title=title, due=due)
    finally:
        await client.close()
    return {"external_id": card.get("id", task_id), "title": title, "status": "created"}

