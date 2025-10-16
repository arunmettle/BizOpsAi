from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select

from app.data.models import KpiWeekly
from app.data.repository import session_scope
from app.utils.dates import week_start


@dataclass
class WeekSummary:
    revenue: float
    net: float
    refunds: float
    top_skus: list[dict[str, Any]]
    comparison_vs_prev_pct: float


async def compute_week_summary(tenant_id: int, start: date, end: date) -> WeekSummary:
    start_week = week_start(start)
    prev_week = start_week - timedelta(days=7)
    async with session_scope() as s:
        cur = await s.execute(select(KpiWeekly).where(KpiWeekly.tenant_id == tenant_id, KpiWeekly.week_start == start_week))
        curr: KpiWeekly | None = cur.scalar_one_or_none()
        prev = await s.execute(select(KpiWeekly).where(KpiWeekly.tenant_id == tenant_id, KpiWeekly.week_start == prev_week))
        prevw: KpiWeekly | None = prev.scalar_one_or_none()

    revenue = float(curr.revenue if curr else 0)
    net = float(curr.net if curr else 0)
    refunds = float(curr.refunds if curr else 0)
    top = [
        {"name": k, "rev": float(v)} for k, v in (curr.top_sku_json or {}).items()
    ] if curr else []
    prev_net = float(prevw.net if prevw else 0)
    vs_prev_pct = ((net - prev_net) / prev_net * 100.0) if prev_net else 0.0
    return WeekSummary(revenue=revenue, net=net, refunds=refunds, top_skus=top, comparison_vs_prev_pct=vs_prev_pct)

