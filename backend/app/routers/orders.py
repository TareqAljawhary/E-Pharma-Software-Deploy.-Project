"""Customer side of the two-stage checkout."""
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import (Order, OrderItem, OrderStatus, PaymentMethod, Prescription, PrescriptionStatus, Product,
                        Role, User)
from app.schemas.order import CheckoutIn, OrderOut, PaymentIn
from app.services import delivery
from app.services.audit import log_action
from app.services.marketplace import apply_commission, delivery_fee_for, is_sellable
from app.services.payment import DECLINED_TEST_CARD, card_brand
from app.services.order_workflow import initial_status, transition
from app.services.upload_validation import store_file, validate_prescription

router = APIRouter(prefix="/orders", tags=["orders"])
customer_only = require_roles(Role.CUSTOMER)


def _own_order(db: Session, order_id: int, user: User) -> Order:
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order


def _create_orders(body: CheckoutIn, db: Session, user: User) -> list[Order]:
    """Turn the cart into orders: one order per pharmacy, like a marketplace.
    Each pharmacy then reviews, ships and is paid for its own order."""
    groups: dict[int | None, list[tuple[Product, int]]] = {}
    for line in body.items:
        product = db.get(Product, line.product_id)
        if not is_sellable(product):
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Product {line.product_id} not found")
        if product.stock_quantity < line.quantity:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Not enough stock for {product.name}")
        groups.setdefault(product.pharmacy_id, []).append((product, line.quantity))

    # One delivery fee for the whole cart (E-Pharma ships it together), free from the free-delivery amount.
    # It is added to the first order; the other orders of the same cart have no fee.
    cart_amount = sum((p.price * q for lines in groups.values() for p, q in lines), Decimal("0"))
    fee = delivery_fee_for(db, cart_amount)

    orders = []
    for pharmacy_id, lines in groups.items():
        order = Order(user_id=user.id, status=OrderStatus.READY_FOR_PAYMENT, pharmacy_id=pharmacy_id)
        if body.shipping:
            s = body.shipping
            order.shipping_name, order.shipping_phone = s.full_name, s.phone
            order.shipping_city, order.shipping_district, order.shipping_address = s.city, s.district, s.address
        for product, qty in lines:
            order.items.append(OrderItem(product=product, quantity=qty, unit_price=product.price))
        order.delivery_fee = fee if not orders else Decimal("0.00")
        order.status = initial_status(order)
        db.add(order)
        db.flush()
        log_action(db, user, f"CREATED->{order.status.value}", "order", order.id,
                   f"pharmacy={pharmacy_id}" if pharmacy_id else None)
        orders.append(order)
    db.commit()
    return orders


@router.post("/checkout", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def checkout(body: CheckoutIn, db: Session = Depends(get_db), user: User = Depends(customer_only)):
    """Create one order from a cart whose products all come from the same pharmacy.
    If any item is controlled, payment is locked (FR4). For mixed carts use /orders/checkout-split."""
    pharmacies = {db.get(Product, line.product_id).pharmacy_id if db.get(Product, line.product_id) else None
                  for line in body.items}
    if len(pharmacies) > 1:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "These products come from different pharmacies. Use checkout-split.")
    return _create_orders(body, db, user)[0]


@router.post("/checkout-split", response_model=list[OrderOut], status_code=status.HTTP_201_CREATED)
def checkout_split(body: CheckoutIn, db: Session = Depends(get_db), user: User = Depends(customer_only)):
    """Create one order per pharmacy in the cart (Trendyol style). Returns all new orders."""
    return _create_orders(body, db, user)


@router.get("", response_model=list[OrderOut])
def my_orders(db: Session = Depends(get_db), user: User = Depends(customer_only)):
    return db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc())).all()


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(customer_only)):
    return _own_order(db, order_id, user)


@router.post("/{order_id}/prescription", response_model=OrderOut)
async def upload_prescription(
    order_id: int,
    file: UploadFile = File(..., description="PDF or PNG, at most 5 MB"),
    db: Session = Depends(get_db),
    user: User = Depends(customer_only),
):
    """Upload (or re-upload after rejection) the prescription for a locked order (FR5, FR7)."""
    order = _own_order(db, order_id, user)
    if order.status not in (OrderStatus.AWAITING_PRESCRIPTION, OrderStatus.REJECTED):
        raise HTTPException(status.HTTP_409_CONFLICT, "This order does not accept a prescription now")

    data, mime, ext = await validate_prescription(file)
    path = store_file(data, ext)

    if order.prescription is None:
        order.prescription = Prescription(file_path=path, mime_type=mime)
    else:  # re-upload after rejection: reset the review
        p = order.prescription
        p.file_path, p.mime_type = path, mime
        p.status, p.reviewed_by, p.review_note, p.reviewed_at = PrescriptionStatus.PENDING_REVIEW, None, None, None

    transition(db, order, OrderStatus.PENDING_REVIEW, user, detail="prescription uploaded")
    db.commit()
    return order


@router.post("/{order_id}/pay", response_model=OrderOut)
def pay(order_id: int, body: PaymentIn, db: Session = Depends(get_db), user: User = Depends(customer_only)):
    """Choose how to pay (simulated). Only allowed for APPROVED or READY_FOR_PAYMENT orders.

    - CARD: the card details are checked (no real gateway), the order becomes PAID.
    - CASH_ON_DELIVERY: the order becomes CONFIRMED_COD; the customer pays the courier.
    Either way the stock is reserved and the expected delivery date is fixed.
    """
    order = _own_order(db, order_id, user)
    if body.method == "CARD":
        transition(db, order, OrderStatus.PAID, user, detail="card")  # raises if the order is still locked
        if body.card.number == DECLINED_TEST_CARD:
            db.rollback()
            raise HTTPException(status.HTTP_402_PAYMENT_REQUIRED, "The bank declined this card (test card)")
        order.payment_method = PaymentMethod.CARD
        order.card_brand = card_brand(body.card.number)
        order.card_last4 = body.card.number[-4:]
    else:
        transition(db, order, OrderStatus.CONFIRMED_COD, user, detail="cash on delivery")
        order.payment_method = PaymentMethod.CASH_ON_DELIVERY

    for item in order.items:
        if item.product.stock_quantity < item.quantity:
            db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, f"{item.product.name} is out of stock")
        item.product.stock_quantity -= item.quantity

    apply_commission(db, order)  # the platform's share, fixed now
    now = datetime.now(timezone.utc)
    order.confirmed_at = now.replace(tzinfo=None)
    est = delivery.estimate(order.shipping_city, "normal", start=now)  # review is done by now
    order.delivery_earliest, order.delivery_latest = est.earliest, est.latest
    db.commit()
    return order

