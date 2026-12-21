from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException

from src.api.auth import require_bearer_token
from src.data.insights import get_insights

router = APIRouter(dependencies=[Depends(require_bearer_token)], tags=["insights"])

SYMBOL = re.compile(r"^[A-Za-z0-9.\-^=]{1,16}$")


@router.get("/insights/{symbol}")
async def insights(symbol: str) -> dict:
    if not SYMBOL.match(symbol):
        raise HTTPException(status_code=400, detail="invalid symbol")
    return await get_insights(symbol)
