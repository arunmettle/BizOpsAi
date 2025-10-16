from __future__ import annotations

import logging
from typing import Any

from pydantic import BaseModel, Field

from app.integrations.sheets_client import make_sheets_client
from app.mcp.components import table_component

logger = logging.getLogger(__name__)


class ReadSheetInput(BaseModel):
    spreadsheet_id: str = Field(alias="spreadsheetId")
    range_: str | None = Field(default=None, alias="range")
    summarize: bool = Field(default=True)


def _to_rows(values: list[list[str]]) -> tuple[list[str], list[dict[str, Any]]]:
    headers: list[str] = []
    items: list[dict[str, Any]] = []
    if not values:
        return headers, items
    # First row as headers if all non-empty; else generate generic headers
    first = values[0]
    if all(v is not None and str(v).strip() != "" for v in first):
        headers = [str(h) for h in first]
        data_rows = values[1:]
    else:
        headers = [f"col{i+1}" for i in range(len(first))]
        data_rows = values
    for row in data_rows:
        rec = {headers[i]: (row[i] if i < len(row) else None) for i in range(len(headers))}
        items.append(rec)
    return headers, items


def _numeric_summary(headers: list[str], rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    summary: dict[str, dict[str, float]] = {}
    for h in headers:
        nums: list[float] = []
        for r in rows:
            v = r.get(h)
            if v is None:
                continue
            try:
                nums.append(float(v))
            except Exception:
                continue
        if nums:
            total = sum(nums)
            summary[h] = {
                "count": float(len(nums)),
                "sum": total,
                "avg": (total / len(nums)) if nums else 0.0,
                "min": min(nums),
                "max": max(nums),
            }
    return summary


MAX_ROWS = 5000
MAX_CELLS = 200_000
SUMMARY_SAMPLE_ROWS = 2000


async def run(tenant_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    data = ReadSheetInput.model_validate(payload)
    client = await make_sheets_client(tenant_id)
    if client is None:
        logger.info("Google Sheets client unavailable for tenant_id=%s; prompting connection", tenant_id)
        return {"needsConnection": True, "providers": ["google"]}

    try:
        if not data.range_:
            meta = await client.get_metadata(spreadsheet_id=data.spreadsheet_id)
            sheets = (meta.get("sheets") or [])
            if not sheets:
                return {"error": "No sheets found in spreadsheet"}
            title = sheets[0]["properties"]["title"]
            data.range_ = title  # fetch entire first sheet
            logger.info(
                "No range provided. Using first sheet title '%s' for tenant_id=%s",
                title,
                tenant_id,
            )
        logger.info(
            "Fetching Google Sheet for tenant_id=%s spreadsheet=%s range=%s",
            tenant_id,
            data.spreadsheet_id,
            data.range_,
        )
        sheet = await client.fetch_sheet(spreadsheet_id=data.spreadsheet_id, range_=data.range_)
    finally:
        await client.close()

    values: list[list[str]] = sheet.get("values", [])
    headers, rows = _to_rows(values)
    total_rows = len(rows)
    max_cols = max((len(r) for r in values), default=0)
    est_cells = total_rows * max_cols
    too_large = total_rows > MAX_ROWS or est_cells > MAX_CELLS

    sample_for_summary = rows[:SUMMARY_SAMPLE_ROWS] if too_large else rows
    ns = _numeric_summary(headers, sample_for_summary) if data.summarize else {}
    narrative_parts: list[str] = []
    if headers:
        narrative_parts.append(f"Columns: {', '.join(headers)}")
    narrative_parts.append(f"Rows: {len(rows)}")
    if too_large:
        narrative_parts.append(
            "Large sheet detected; showing a sample. Provide a narrower 'range' like 'Sheet1!A1:F500'."
        )
    if ns:
        numeric_cols = ", ".join(k for k in ns.keys())
        narrative_parts.append(f"Numeric columns summarized: {numeric_cols}")
    narrative = "; ".join(narrative_parts)

    component = table_component(rows[:50])  # limit render size
    return {
        "result": {
            "headers": headers,
            "rowCount": len(rows),
            "numericSummary": ns,
            "narrative": narrative,
            "sampleRows": rows[:10],
            "tooLarge": too_large,
        },
        "component": component,
    }
