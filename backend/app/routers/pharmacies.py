"""Public: the verified pharmacies, their location on the map and their store page."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Pharmacy, PharmacyStatus, Product
from app.schemas.pharmacy import PharmacyPublicOut

router = APIRouter(prefix="/pharmacies", tags=["pharmacies"])


def _counts(db: Session) -> dict[int, int]:
    rows = db.execute(select(Product.pharmacy_id, func.count()).where(Product.is_active.is_(True))
                      .group_by(Product.pharmacy_id)).all()
    return {pid: n for pid, n in rows if pid is not None}


def _public(p: Pharmacy, counts: dict[int, int]) -> PharmacyPublicOut:
    out = PharmacyPublicOut.model_validate(p)
    out.product_count = counts.get(p.id, 0)
    return out


@router.get("", response_model=list[PharmacyPublicOut])
def list_pharmacies(db: Session = Depends(get_db)):
    """Only pharmacies an admin has verified. The shop sorts them by distance in the browser."""
    counts = _counts(db)
    rows = db.scalars(select(Pharmacy).where(Pharmacy.status == PharmacyStatus.APPROVED).order_by(Pharmacy.name))
    return [_public(p, counts) for p in rows]


@router.get("/{pharmacy_id}", response_model=PharmacyPublicOut)
def get_pharmacy(pharmacy_id: int, db: Session = Depends(get_db)):
    p = db.get(Pharmacy, pharmacy_id)
    if p is None or p.status != PharmacyStatus.APPROVED:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pharmacy not found")
    return _public(p, _counts(db))
