"""Delivery inside Türkiye: list of provinces and expected delivery dates."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.pharmacy import DeliveryFeeOut
from app.services.marketplace import delivery_settings

from app.schemas.delivery import DeliveryEstimateOut
from app.services import delivery

router = APIRouter(prefix="/delivery", tags=["delivery"])


@router.get("/cities", response_model=list[str])
def cities():
    """The 81 provinces we deliver to (for the address dropdown)."""
    return delivery.PROVINCES


@router.get("/estimate", response_model=DeliveryEstimateOut)
def estimate(city: str = Query(..., description="Province, e.g. İzmir"),
             order_type: str = Query("normal", description="normal, prescription or import")):
    """Expected delivery window if the order is confirmed now."""
    if delivery.normalise_city(city) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown city: choose one of the 81 provinces")
    if order_type not in delivery.ORDER_TYPES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "order_type must be normal, prescription or import")
    return delivery.estimate(city, order_type)


@router.get("/fee", response_model=DeliveryFeeOut)
def fee(db: Session = Depends(get_db)):
    """The delivery fee, and the cart amount from which delivery is free (shown in the cart)."""
    f, free_over = delivery_settings(db)
    return DeliveryFeeOut(fee=f, free_over=free_over)
