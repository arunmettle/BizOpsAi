from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.core.config import get_settings

router = APIRouter(prefix="/v1/dev", tags=["dev"])


@router.post("/seed")
async def seed() -> dict[str, str]:
    settings = get_settings()
    if settings.env == "prod":
        raise HTTPException(status_code=403, detail="Disabled in prod")
    from app.scripts.seed import main as seed_main
    import asyncio

    await seed_main()
    return {"status": "seeded"}

