from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any
import logging

from pydantic import BaseModel, Field

from app.mcp.components import table_component
from app.services.ar_service import AgingResult, build_aging
from app.integrations.stripe_client import make_stripe_client
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class UnpaidInput(BaseModel):
    as_of: date = Field(alias="asOf")


async def run(tenant_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    data = UnpaidInput.model_validate(payload)

    client = await make_stripe_client(tenant_id)
    if client is None:
        logger.info("Stripe client unavailable for tenant_id=%s; prompting connection", tenant_id)
        return {"needsConnection": True, "providers": ["stripe"]}

    try:
        # Fetch all statuses to allow grouping in client display
        statuses = ["draft", "open", "uncollectible", "paid", "void"]
        fetched: dict[str, list[dict[str, Any]]] = {}
        for st in statuses:
            logger.info(
                "Fetching Stripe invoices for tenant_id=%s as_of=%s (status=%s)",
                tenant_id,
                data.as_of,
                st,
            )
            fetched[st] = await client.list_invoices(status=st)
    finally:
        await client.close()

    draft_invs = fetched.get("draft", [])
    open_invs = fetched.get("open", [])
    uncollectible_invs = fetched.get("uncollectible", [])
    paid_invs = fetched.get("paid", [])
    void_invs = fetched.get("void", [])

    stripe_invoices = [*draft_invs, *open_invs, *uncollectible_invs, *paid_invs, *void_invs]
    logger.info(
        "Stripe invoices fetched for tenant_id=%s: draft=%d, open=%d, uncollectible=%d, paid=%d, void=%d, total=%d",
        tenant_id,
        len(draft_invs),
        len(open_invs),
        len(uncollectible_invs),
        len(paid_invs),
        len(void_invs),
        len(stripe_invoices),
    )

    # Map Stripe invoices to our simple schema for aging
    invoices: list[dict[str, Any]] = []
    for inv in stripe_invoices:
        number = inv.get("number") or inv.get("id", "")
        customer = inv.get("customer") or ""
        status = inv.get("status", "")
        # due_date is a Unix timestamp (seconds) when present for send_invoice invoices
        if inv.get("due_date") is not None:
            due_ts = int(inv["due_date"])  # seconds
            due = datetime.fromtimestamp(due_ts, tz=timezone.utc).date()
        else:
            # If no due_date, treat as due as of query date so it falls in 0-30 bucket
            due = data.as_of
        amount_due = float(inv.get("amount_due", 0)) / 100.0
        invoices.append({
            "invoice": str(number),
            "customer": str(customer),
            "due": due,
            "amount": amount_due,
            "status": str(status),
        })

    # Compute aging only for invoices that can be outstanding
    unpaid_statuses = {"draft", "open", "uncollectible"}
    aging_source = [i for i in invoices if i.get("status") in unpaid_statuses]
    result: AgingResult = build_aging(aging_source, data.as_of)
    logger.info(
        "Aging computed for tenant_id=%s as_of=%s: totals=%s items=%d",
        tenant_id,
        data.as_of,
        result.totals,
        len(result.items),
    )
    suggested = "Following up on your overdue invoice. Kindly arrange payment at your earliest convenience."
    component = table_component(result.items)
    return {"result": {"aging": result.totals, "items": result.items, "suggestedEmail": suggested}, "component": component}
