from __future__ import annotations

import asyncio
import pytest

from app.mcp.tools import create_task


@pytest.mark.asyncio
async def test_create_task_requires_confirmation():
    res = await create_task.run(tenant_id=1, payload={"title": "Test", "system": "trello", "confirm": False})
    assert res.get("requiresConfirmation") is True

