from __future__ import annotations

import jsonschema

from app.mcp import schemas


def test_summarize_week_schema_roundtrip():
    data = {"from": "2025-09-01", "to": "2025-09-07"}
    jsonschema.validate(instance=data, schema=schemas.summarize_week_input)

    output = {
        "revenue": 0,
        "net": 0,
        "refunds": 0,
        "topSkus": [{"name": "SKU-1", "rev": 100}],
        "comparison": {"vsPrevWeekPct": 0},
        "narrative": "string",
    }
    jsonschema.validate(instance=output, schema=schemas.summarize_week_output)


def test_unpaid_invoices_schema():
    data = {"asOf": "2025-10-01"}
    jsonschema.validate(instance=data, schema=schemas.unpaid_invoices_input)

    output = {
        "aging": {"0-30": 0, "31-60": 0, "61-90": 0, "90+": 0},
        "items": [],
        "suggestedEmail": "string",
    }
    jsonschema.validate(instance=output, schema=schemas.unpaid_invoices_output)


def test_create_task_input_schema():
    data = {"title": "Do thing", "system": "trello", "confirm": False}
    jsonschema.validate(instance=data, schema=schemas.create_task_input)

