from __future__ import annotations

from datetime import date, timedelta


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())

