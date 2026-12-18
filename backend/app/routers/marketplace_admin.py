"""Admin side of the marketplace: verify pharmacists, set the commission, see every sale."""
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import Order, Pharmacy, PharmacyDocument, PharmacyStatus, Role, User
from app.schemas.pharmacy import (CommissionIn, CommissionOut, DeliveryFeeIn, DeliveryFeeOut, PharmacyDecisionIn, PharmacyOut, PharmacySalesOut,
                                  SalesSummaryOut)
from app.services.audit import log_action
from app.services.marketplace import (SOLD_STATUSES, commission_rate, delivery_settings, money, set_commission_rate,
                                      set_delivery_settings)

admin_only = require_roles(Role.ADMIN)
router = APIRouter(prefix="/admin", tags=["admin: marketplace"])


@router.get("/pharmacies", response_model=list[PharmacyOut])
def pharmacies(status_filter: PharmacyStatus | None = None, db: Session = Depends(get_db),
               _: User = Depends(admin_only)):
    """All pharmacies, applications waiting for a check first."""
    stmt = select(Pharmacy)
    if status_filter is not None:
        stmt = stmt.where(Pharmacy.status == status_filter)
    rows = db.scalars(stmt).all()
    order = {PharmacyStatus.PENDING: 0, PharmacyStatus.APPROVED: 1, PharmacyStatus.SUSPENDED: 2,
             PharmacyStatus.REJECTED: 3}
    return sorted(rows, key=lambda p: (order[p.status], p.name.lower()))


@router.get("/pharmacies/{pharmacy_id}", response_model=PharmacyOut)
def pharmacy(pharmacy_id: int, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    p = db.get(Pharmacy, pharmacy_id)
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pharmacy not found")
    return p


@router.get("/pharmacy-documents/{document_id}/file")
def document_file(document_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    doc = db.get(PharmacyDocument, document_id)
    if doc is None or not Path(doc.file_path).is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    log_action(db, user, "VIEW_FILE", "pharmacy_document", doc.id)
    db.commit()
    return FileResponse(doc.file_path, media_type=doc.mime_type, filename=doc.original_name)


@router.post("/pharmacies/{pharmacy_id}/decision", response_model=PharmacyOut)
def decide(pharmacy_id: int, body: PharmacyDecisionIn, db: Session = Depends(get_db),
           admin: User = Depends(admin_only)):
    """Approve (the store opens), reject (with a reason the pharmacist sees) or suspend a pharmacy."""
    p = db.get(Pharmacy, pharmacy_id)
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pharmacy not found")
    note = (body.note or "").strip() or None
    if body.status == PharmacyStatus.PENDING:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Choose approve, reject or suspend")
    if body.status in (PharmacyStatus.REJECTED, PharmacyStatus.SUSPENDED) and not note:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            "Write a short reason: the pharmacist will see it")
    if body.status == PharmacyStatus.APPROVED and p.owner is not None and p.owner.role != Role.PHARMACIST:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The owner of this pharmacy is not a pharmacist account")
    old = p.status
    p.status, p.admin_note = body.status, note
    p.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    log_action(db, admin, f"pharmacy.{old.value}->{body.status.value}", "pharmacy", p.id, note)
    db.commit()
    return p


@router.get("/commission", response_model=CommissionOut)
def get_commission(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return CommissionOut(rate=commission_rate(db))


@router.put("/commission", response_model=CommissionOut)
def put_commission(body: CommissionIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    """New rate for future sales. Orders already paid keep the rate they were paid with."""
    old = commission_rate(db)
    set_commission_rate(db, body.rate)
    log_action(db, admin, "commission.changed", "platform", None, f"{old}% -> {body.rate}%")
    db.commit()
    return CommissionOut(rate=body.rate)


@router.get("/delivery-fee", response_model=DeliveryFeeOut)
def get_delivery_fee(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    fee, free_over = delivery_settings(db)
    return DeliveryFeeOut(fee=fee, free_over=free_over)


@router.put("/delivery-fee", response_model=DeliveryFeeOut)
def put_delivery_fee(body: DeliveryFeeIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    """New delivery fee and free-delivery amount for future checkouts. Existing orders keep their fee."""
    old_fee, old_free = delivery_settings(db)
    set_delivery_settings(db, body.fee, body.free_over)
    log_action(db, admin, "delivery_fee.changed", "platform", None,
               f"{old_fee} TL (free over {old_free}) -> {body.fee} TL (free over {body.free_over})")
    db.commit()
    return DeliveryFeeOut(fee=body.fee, free_over=body.free_over)


@router.get("/sales", response_model=SalesSummaryOut)
def sales(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    """Every pharmacy's sales, the platform commission earned and what each pharmacy is owed."""
    sold = db.scalars(select(Order).where(Order.status.in_(SOLD_STATUSES))).all()
    rows: dict[int, PharmacySalesOut] = {}
    for p in db.scalars(select(Pharmacy).where(Pharmacy.status != PharmacyStatus.PENDING)):
        rows[p.id] = PharmacySalesOut(pharmacy_id=p.id, pharmacy_name=p.name, status=p.status, orders=0,
                                      items_sold=0, sales=Decimal(0), commission=Decimal(0), payout=Decimal(0))
    for o in sold:
        r = rows.get(o.pharmacy_id)
        if r is None:
            continue
        c = o.commission_amount or Decimal(0)
        r.orders += 1
        r.items_sold += sum(i.quantity for i in o.items)
        r.sales += o.subtotal
        r.commission += c
        r.payout += o.subtotal - c
    lst = sorted(rows.values(), key=lambda r: (-r.sales, r.pharmacy_name))
    for r in lst:
        r.sales, r.commission, r.payout = money(r.sales), money(r.commission), money(r.payout)
    total = lambda f: money(sum((getattr(r, f) for r in lst), Decimal(0)))  # noqa: E731
    return SalesSummaryOut(commission_rate=commission_rate(db), orders=sum(r.orders for r in lst),
                           sales=total("sales"), commission=total("commission"), payout=total("payout"),
                           delivery_fees=money(sum((o.delivery_fee or Decimal(0) for o in sold), Decimal(0))),
                           pharmacies=lst)
