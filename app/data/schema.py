from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class TenantDTO(BaseModel):
    id: int
    org_name: str
    plan: str
    created_at: datetime


class UserDTO(BaseModel):
    id: int
    tenant_id: int
    email: EmailStr
    role: str
    created_at: datetime


class KpiWeeklyDTO(BaseModel):
    tenant_id: int
    week_start: date
    revenue: float
    refunds: float
    net: float
    top_sku_json: dict[str, Any]
    cash_in_json: dict[str, Any]
    notes: str | None = None


class ARAgingDTO(BaseModel):
    tenant_id: int
    as_of_date: date
    bucket_0_30: float
    bucket_31_60: float
    bucket_61_90: float
    bucket_90_plus: float
    details_json: dict[str, Any]


class TaskDTO(BaseModel):
    tenant_id: int
    external_system: str
    external_id: str
    title: str
    status: str
    due_date: date | None = None

