from __future__ import annotations

from datetime import date, datetime, timedelta

from app.core.config import get_settings
from app.data.models import KpiWeekly, Tenant
from app.data.repository import session_scope
from app.utils.dates import week_start


async def main() -> None:
    settings = get_settings()
    if settings.env == "prod":
        raise RuntimeError("Seed disabled in prod")
    async with session_scope() as s:
        t = Tenant(org_name="Demo Org", plan="demo")
        s.add(t)
    # Add simple KPI rows for last two weeks
    today = date.today()
    this_week = week_start(today)
    prev_week = this_week - timedelta(days=7)
    async with session_scope() as s:
        s.add(
            KpiWeekly(
                tenant_id=1,
                week_start=this_week,
                revenue=12000,
                refunds=500,
                net=11500,
                top_sku_json={"SKU-1": 5000, "SKU-2": 3000},
                cash_in_json={"bank": 11000},
                notes="Demo data",
            )
        )
        s.add(
            KpiWeekly(
                tenant_id=1,
                week_start=prev_week,
                revenue=10000,
                refunds=400,
                net=9600,
                top_sku_json={"SKU-1": 4000, "SKU-3": 2000},
                cash_in_json={"bank": 9000},
                notes="Demo data",
            )
        )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())

