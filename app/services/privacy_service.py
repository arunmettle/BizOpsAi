from __future__ import annotations

import io
import json
import zipfile
from typing import Any

from sqlalchemy import delete, select

from app.data.models import ARAging, AuditEvent, Connection, KpiWeekly
from app.data.repository import session_scope


async def revoke_connections(tenant_id: int) -> int:
    async with session_scope() as s:
        res = await s.execute(delete(Connection).where(Connection.tenant_id == tenant_id))
        s.add(AuditEvent(tenant_id=tenant_id, user_id=None, event="privacy.revoke", payload_json={}))
        return res.rowcount or 0


async def delete_tenant_data(tenant_id: int) -> int:
    total = 0
    async with session_scope() as s:
        for model in (KpiWeekly, ARAging, AuditEvent):
            res = await s.execute(delete(model).where(model.tenant_id == tenant_id))
            total += res.rowcount or 0
        s.add(AuditEvent(tenant_id=tenant_id, user_id=None, event="privacy.delete", payload_json={}))
    return total


async def export_tenant_data(tenant_id: int) -> bytes:
    async with session_scope() as s:
        data: dict[str, Any] = {}
        for name, model in ("kpis", KpiWeekly), ("ar", ARAging), ("audit", AuditEvent):
            rows = await s.execute(select(model).where(model.tenant_id == tenant_id))
            items = []
            for r in rows.scalars():
                d = {c.name: getattr(r, c.name) for c in r.__table__.columns}
                for k, v in list(d.items()):
                    if hasattr(v, "isoformat"):
                        d[k] = v.isoformat()  # type: ignore[assignment]
                items.append(d)
            data[name] = items
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as z:
        for k, v in data.items():
            z.writestr(f"{k}.json", json.dumps(v, indent=2))
    return buf.getvalue()

