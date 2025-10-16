from __future__ import annotations

from datetime import date

from app.services.kpi_service import WeekSummary, compute_week_summary


async def generate_weekly_report(tenant_id: int, start: date, end: date) -> dict:
    ks: WeekSummary = await compute_week_summary(tenant_id=tenant_id, start=start, end=end)
    narrative = (
        f"Revenue {ks.revenue:.2f}, Net {ks.net:.2f}, Refunds {ks.refunds:.2f}. "
        f"WoW change {ks.comparison_vs_prev_pct:.1f}%"
    )
    return {
        "revenue": ks.revenue,
        "net": ks.net,
        "refunds": ks.refunds,
        "topSkus": ks.top_skus,
        "comparison": {"vsPrevWeekPct": ks.comparison_vs_prev_pct},
        "narrative": narrative,
    }

