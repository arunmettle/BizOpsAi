from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.services.task_service import create_trello_task


class CreateTaskInput(BaseModel):
    title: str
    due: date | None = None
    system: str
    confirm: bool = Field(default=False)


async def run(tenant_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    data = CreateTaskInput.model_validate(payload)
    if not data.confirm:
        return {"requiresConfirmation": True, "message": "Creating a Trello card. Proceed?"}
    settings = get_settings()
    if data.system == "trello":
        if not settings.trello_key or not settings.trello_token:
            return {"needsConnection": True, "providers": ["trello"]}
        result = await create_trello_task(
            tenant_id=tenant_id,
            list_id="demo-list",
            title=data.title,
            due=data.due,
            key=settings.trello_key,
            token=settings.trello_token,
        )
        return {"result": result}
    return {"error": "Unsupported system"}

