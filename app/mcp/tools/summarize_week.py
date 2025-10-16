from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any
import logging

from pydantic import BaseModel, Field

from app.mcp.components import kpi_card_component
from app.services.report_service import generate_weekly_report
from app.integrations.stripe_client import make_stripe_client

logger = logging.getLogger(__name__)


class SummarizeInput(BaseModel):
    from_date: date = Field(alias="from")
    to_date: date = Field(alias="to")


async def run(tenant_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    data = SummarizeInput.model_validate(payload)

    # Try Stripe-derived summary first to mirror production behavior
    client = await make_stripe_client(tenant_id)
    if client is not None:
        try:
            # Current period
            logger.info(
                "Fetching Stripe charges for tenant_id=%s from=%s to=%s",
                tenant_id,
                data.from_date,
                data.to_date,
            )
            cur_charges = await client.list_payments(from_date=data.from_date, to_date=data.to_date)

            # Previous week period
            prev_from = data.from_date - timedelta(days=7)
            prev_to = data.to_date - timedelta(days=7)
            logger.info(
                "Fetching Stripe charges (prev week) for tenant_id=%s from=%s to=%s",
                tenant_id,
                prev_from,
                prev_to,
            )
            prev_charges = await client.list_payments(from_date=prev_from, to_date=prev_to)
        finally:
            await client.close()

        def _summarize(charges: list[dict[str, Any]]) -> tuple[float, float]:
            # returns (revenue, refunds)
            rev_cents = 0
            refund_cents = 0
            for ch in charges:
                # consider only succeeded/paid charges as revenue
                status = ch.get("status")
                paid = ch.get("paid", False)
                if status == "succeeded" or paid:
                    rev_cents += int(ch.get("amount", 0))
                    refund_cents += int(ch.get("amount_refunded", 0))
            return rev_cents / 100.0, refund_cents / 100.0

        revenue, refunds = _summarize(cur_charges)
        prev_revenue, prev_refunds = _summarize(prev_charges)
        net = revenue - refunds
        prev_net = prev_revenue - prev_refunds
        vs_prev_pct = ((net - prev_net) / prev_net * 100.0) if prev_net else 0.0

        logger.info(
            "Stripe weekly summary tenant_id=%s: revenue=%.2f refunds=%.2f net=%.2f vs_prev=%.1f",
            tenant_id,
            revenue,
            refunds,
            net,
            vs_prev_pct,
        )

        summary = {
            "revenue": revenue,
            "net": net,
            "refunds": refunds,
            "topSkus": [],  # Not available from charges without expansions; leave empty
            "comparison": {"vsPrevWeekPct": vs_prev_pct},
            "narrative": (
                f"Revenue {revenue:.2f}, Net {net:.2f}, Refunds {refunds:.2f}. "
                f"WoW change {vs_prev_pct:.1f}%"
            ),
        }
    else:
        logger.info("No Stripe client for tenant_id=%s; falling back to DB summary", tenant_id)
        summary = await generate_weekly_report(tenant_id=tenant_id, start=data.from_date, end=data.to_date)

    component = kpi_card_component(
        revenue=summary["revenue"],
        net=summary["net"],
        refunds=summary["refunds"],
        vs_prev_week=summary["comparison"]["vsPrevWeekPct"],
    )
    return {"result": summary, "component": component}
