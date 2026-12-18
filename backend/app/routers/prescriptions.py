"""Pharmacist dashboard: review queue and decisions (FR6)."""
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models import Order, OrderStatus, Pharmacy, PharmacyStatus, Prescription, PrescriptionStatus, Role, User
from app.services.marketplace import approved_pharmacy
from app.schemas.order import OrderOut, ReviewIn
from app.services.audit import log_action
from app.services.order_workflow import transition

router = APIRouter(prefix="/prescriptions", tags=["pharmacist"])
pharmacist_only = require_roles(Role.PHARMACIST)


@router.get("/queue", response_model=list[OrderOut])
def pending_queue(db: Session = Depends(get_db), pharmacy: Pharmacy = Depends(approved_pharmacy)):
    """Orders placed with your pharmacy that wait for a prescription review, oldest first.
    Only verified pharmacies get here."""
    stmt = (select(Order).where(Order.status == OrderStatus.PENDING_REVIEW, Order.pharmacy_id == pharmacy.id)
            .order_by(Order.created_at, Order.id))
    return db.scalars(stmt).all()


@router.post("/orders/{order_id}/review", response_model=OrderOut)
def review(order_id: int, body: ReviewIn, db: Session = Depends(get_db),
           pharmacy: Pharmacy = Depends(approved_pharmacy), user: User = Depends(pharmacist_only)):
    order = db.get(Order, order_id)
    if order is None or order.pharmacy_id != pharmacy.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    if not body.approve and not (body.note and body.note.strip()):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "A note is required when rejecting")

    new_status = OrderStatus.APPROVED if body.approve else OrderStatus.REJECTED
    transition(db, order, new_status, user, detail=body.note)
    p = order.prescription
    p.status = PrescriptionStatus.APPROVED if body.approve else PrescriptionStatus.REJECTED
    p.reviewed_by, p.review_note, p.reviewed_at = user.id, body.note, datetime.now(timezone.utc)
    db.commit()
    return order


@router.get("/{prescription_id}/file")
def download_file(prescription_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Only the order's customer, the selling pharmacy's (verified) pharmacist and admins can open it."""
    p = db.get(Prescription, prescription_id)
    if p is None or (user.role == Role.CUSTOMER and p.order.user_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Prescription not found")
    if user.role == Role.PHARMACIST:
        ph = p.order.pharmacy
        if ph is not None and (ph.owner_id != user.id or ph.status != PharmacyStatus.APPROVED):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Prescription not found")
    if not Path(p.file_path).is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File missing")
    log_action(db, user, "VIEW_FILE", "prescription", p.id)
    db.commit()
    return FileResponse(p.file_path, media_type=p.mime_type, filename=f"prescription-{p.id}{Path(p.file_path).suffix}")
