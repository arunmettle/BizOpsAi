from __future__ import annotations

from datetime import date, timedelta

from app.services.ar_service import AgingResult, build_aging


def test_build_aging():
    today = date(2025, 10, 1)
    invoices = [
        {"invoice": "A", "customer": "Acme", "due": today - timedelta(days=10), "amount": 100.0},
        {"invoice": "B", "customer": "Beta", "due": today - timedelta(days=45), "amount": 200.0},
        {"invoice": "C", "customer": "Cyan", "due": today - timedelta(days=75), "amount": 300.0},
        {"invoice": "D", "customer": "Delta", "due": today - timedelta(days=120), "amount": 400.0},
    ]
    res: AgingResult = build_aging(invoices, today)
    assert res.totals["0-30"] == 100.0
    assert res.totals["31-60"] == 200.0
    assert res.totals["61-90"] == 300.0
    assert res.totals["90+"] == 400.0
    assert len(res.items) == 4

