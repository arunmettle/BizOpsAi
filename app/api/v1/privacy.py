from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.services.privacy_service import delete_tenant_data, export_tenant_data, revoke_connections

router = APIRouter(prefix="/v1/privacy", tags=["privacy"])


@router.delete("/tenants/{tenant_id}")
async def delete_tenant(tenant_id: int) -> dict[str, int]:
    await revoke_connections(tenant_id)
    count = await delete_tenant_data(tenant_id)
    return {"deleted": count}


@router.get("/export/{tenant_id}")
async def export_tenant(tenant_id: int) -> bytes:
    data = await export_tenant_data(tenant_id)
    if not data:
        raise HTTPException(status_code=404, detail="No data")
    return data

