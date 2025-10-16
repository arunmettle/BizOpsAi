from __future__ import annotations

summarize_week_input = {
    "type": "object",
    "properties": {
        "from": {"type": "string", "format": "date"},
        "to": {"type": "string", "format": "date"},
    },
    "required": ["from", "to"],
    "additionalProperties": False,
}

summarize_week_output = {
    "type": "object",
    "properties": {
        "revenue": {"type": "number"},
        "net": {"type": "number"},
        "refunds": {"type": "number"},
        "topSkus": {
            "type": "array",
            "items": {"type": "object", "properties": {"name": {"type": "string"}, "rev": {"type": "number"}}, "required": ["name", "rev"], "additionalProperties": False},
        },
        "comparison": {"type": "object", "properties": {"vsPrevWeekPct": {"type": "number"}}, "required": ["vsPrevWeekPct"], "additionalProperties": False},
        "narrative": {"type": "string"},
    },
    "required": ["revenue", "net", "refunds", "topSkus", "comparison", "narrative"],
    "additionalProperties": False,
}

unpaid_invoices_input = {
    "type": "object",
    "properties": {"asOf": {"type": "string", "format": "date"}},
    "required": ["asOf"],
    "additionalProperties": False,
}

unpaid_invoices_output = {
    "type": "object",
    "properties": {
        "aging": {"type": "object", "properties": {"0-30": {"type": "number"}, "31-60": {"type": "number"}, "61-90": {"type": "number"}, "90+": {"type": "number"}}, "required": ["0-30", "31-60", "61-90", "90+"]},
        "items": {"type": "array", "items": {"type": "object"}},
        "suggestedEmail": {"type": "string"},
    },
    "required": ["aging", "items", "suggestedEmail"],
    "additionalProperties": False,
}

create_task_input = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "minLength": 3},
        "due": {"type": "string", "format": "date"},
        "system": {"type": "string", "enum": ["trello"]},
        "confirm": {"type": "boolean", "default": False},
    },
    "required": ["title", "system"],
    "additionalProperties": False,
}

