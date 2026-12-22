from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.auth import require_bearer_token
from src.api.routers.insights import SYMBOL
from src.data.db_client import get_db
from src.models.orm import PriceAlert
from src.utils.alerts import alerts_enabled

router = APIRouter(prefix="/alerts", dependencies=[Depends(require_bearer_token)], tags=["alerts"])


class AlertRow(BaseModel):
    id: uuid.UUID
    symbol: str
    direction: str
    target: float
    created_at: datetime
    triggered_at: datetime | None
    triggered_price: float | None


class CreateAlertRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=16)
    direction: Literal["above", "below"]
    # Upper bound is what the Numeric(18, 4) column can hold
    target: float = Field(gt=0, lt=10**14)


def _row(a: PriceAlert) -> AlertRow:
    return AlertRow(
        id=a.id,
        symbol=a.symbol,
        direction=a.direction,
        target=float(a.target),
        created_at=a.created_at,
        triggered_at=a.triggered_at,
        triggered_price=float(a.triggered_price) if a.triggered_price is not None else None,
    )


@router.get("")
async def list_alerts(db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(PriceAlert).order_by(PriceAlert.created_at.desc()).limit(100))
    return {"enabled": alerts_enabled(), "alerts": [_row(a) for a in result.scalars().all()]}


@router.post("", status_code=201)
async def create_alert(body: CreateAlertRequest, db: AsyncSession = Depends(get_db)) -> AlertRow:
    if not SYMBOL.match(body.symbol):
        raise HTTPException(status_code=400, detail="invalid symbol")
    alert = PriceAlert(symbol=body.symbol.upper(), direction=body.direction, target=body.target)
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return _row(alert)


@router.delete("/{alert_id}", status_code=204)
async def delete_alert(alert_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    alert = await db.get(PriceAlert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="alert not found")
    await db.delete(alert)
    await db.commit()
