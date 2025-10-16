from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import delete

from app.core.config import get_settings
from app.data.models import ARAging, AuditEvent, KpiWeekly
from app.data.repository import session_scope


async def purge_old_data(tenant_id: int | None = None) -> int:
    settings = get_settings()
    cutoff = date.today() - timedelta(days=settings.retention_days)
    deleted = 0
    async with session_scope() as s:
        for model, col in ((KpiWeekly, KpiWeekly.week_start), (ARAging, ARAging.as_of_date)):
            stmt = delete(model).where(col < cutoff)
            if tenant_id is not None:
                stmt = stmt.where(model.tenant_id == tenant_id)
            res = await s.execute(stmt)
            deleted += res.rowcount or 0
        evt = AuditEvent(
            tenant_id=tenant_id or 0,
            user_id=None,
            event="retention.purge",
            payload_json={"cutoff": str(cutoff), "tenant_id": tenant_id},
        )
        s.add(evt)
    return deleted

