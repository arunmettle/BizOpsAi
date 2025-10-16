from __future__ import annotations

import asyncio
from datetime import date
from typing import Any, Callable

from fastapi import FastAPI, HTTPException

from app.mcp import schemas
from app.mcp.tools import create_task, summarize_week, unpaid_invoices
from app.mcp.tools import read_sheet


ToolFunc = Callable[[int, dict[str, Any]], Any]


def _tool_index() -> dict[str, dict[str, Any]]:
    return {
        "summarize_week": {
            "name": "summarize_week",
            "description": "Summarize KPIs for a week range",
            "input_schema": schemas.summarize_week_input,
            "output_schema": schemas.summarize_week_output,
            "run": summarize_week.run,
        },
        "read_sheet": {
            "name": "read_sheet",
            "description": "Read a Google Sheet range and summarize",
            "input_schema": schemas.read_sheet_input,
            "output_schema": schemas.read_sheet_output,
            "run": read_sheet.run,
        },
        "unpaid_invoices": {
            "name": "unpaid_invoices",
            "description": "List unpaid invoices and aging",
            "input_schema": schemas.unpaid_invoices_input,
            "output_schema": schemas.unpaid_invoices_output,
            "run": unpaid_invoices.run,
        },
        "create_task": {
            "name": "create_task",
            "description": "Create a task in external system (requires confirmation)",
            "input_schema": schemas.create_task_input,
            "output_schema": {"type": "object"},
            "run": create_task.run,
        },
        "ping": {
            "name": "ping",
            "description": "Health check",
            "input_schema": {"type": "object", "properties": {}},
            "output_schema": {"type": "object", "properties": {"status": {"type": "string"}}},
            "run": lambda tenant_id, payload: {"status": "ok"},  # type: ignore[return-value]
        },
    }


app = FastAPI(title="BizOps AI MCP Server")


@app.get("/mcp/list_tools")
async def list_tools() -> dict[str, Any]:
    tools = _tool_index()
    return {
        "tools": [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["input_schema"],
                "output_schema": t["output_schema"],
            }
            for t in tools.values()
        ]
    }


@app.post("/mcp/call_tool/{name}")
async def call_tool(name: str, payload: dict[str, Any]) -> dict[str, Any]:
    tools = _tool_index()
    if name not in tools:
        raise HTTPException(status_code=404, detail="Tool not found")
    # In real scenario, tenant resolution from auth context
    tenant_id = int(payload.get("tenantId", 1))
    args: dict[str, Any] = payload.get("args", {})
    result = await tools[name]["run"](tenant_id, args)  # type: ignore[call-arg]
    return {"tool": name, "data": result}


def main() -> None:
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)


if __name__ == "__main__":
    main()
