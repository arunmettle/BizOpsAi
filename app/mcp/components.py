from __future__ import annotations

from typing import Any


def kpi_card_component(revenue: float, net: float, refunds: float, vs_prev_week: float) -> dict[str, Any]:
    return {
        "type": "kpi_card",
        "props": {
            "metrics": [
                {"label": "Revenue", "value": revenue},
                {"label": "Net", "value": net},
                {"label": "Refunds", "value": refunds},
            ],
            "trend": {"label": "WoW", "valuePct": vs_prev_week},
        },
    }


def table_component(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"type": "table", "props": {"rows": rows, "selectable": True}}

