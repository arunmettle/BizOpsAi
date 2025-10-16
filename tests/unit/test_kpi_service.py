from __future__ import annotations

import asyncio
from datetime import date, timedelta

import pytest

from app.services.kpi_service import WeekSummary


@pytest.mark.asyncio
async def test_week_summary_defaults():
    from app.services.kpi_service import compute_week_summary

    start = date.today() - timedelta(days=date.today().weekday())
    end = start + timedelta(days=6)
    ws: WeekSummary = await compute_week_summary(tenant_id=1, start=start, end=end)
    assert ws.revenue >= 0
    assert ws.net >= 0
    assert ws.refunds >= 0

