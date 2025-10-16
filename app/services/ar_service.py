from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass
class AgingResult:
    totals: dict[str, float]
    items: list[dict[str, Any]]


def _bucket(days: int) -> str:
    if days <= 30:
        return "0-30"
    if days <= 60:
        return "31-60"
    if days <= 90:
        return "61-90"
    return "90+"


def build_aging(invoices: list[dict[str, Any]], as_of: date) -> AgingResult:
    totals: dict[str, float] = {"0-30": 0.0, "31-60": 0.0, "61-90": 0.0, "90+": 0.0}
    items: list[dict[str, Any]] = []
    for inv in invoices:
        due: date = inv["due"]
        amount: float = float(inv["amount"])
        days = (as_of - due).days
        b = _bucket(days)
        totals[b] += amount
        items.append({
            "invoice": inv.get("invoice", ""),
            "customer": inv.get("customer", ""),
            "due": due.isoformat(),
            "amount": amount,
            "bucket": b,
            "status": inv.get("status", ""),
        })
    return AgingResult(totals=totals, items=items)
