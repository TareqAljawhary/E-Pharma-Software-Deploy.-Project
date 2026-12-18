"""The prescription-locking order state machine ("zero-bypass" rule).

Every status change must go through `transition()`. A change is allowed only
if (current status, new status) is in ALLOWED and the user has the role
listed for it. Customers can only move their own orders.
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Order, OrderStatus, PharmacyStatus, Role, User
from app.services.audit import log_action

S = OrderStatus

P, A = Role.PHARMACIST, Role.ADMIN

# Who may make each change. In the marketplace the selling pharmacy reviews prescriptions and
# ships its own orders; an admin can also ship or mark delivered (e.g. to help a pharmacy).
ALLOWED: dict[tuple[OrderStatus, OrderStatus], Role | tuple[Role, ...]] = {
    (S.AWAITING_PRESCRIPTION, S.PENDING_REVIEW): Role.CUSTOMER,  # uploads prescription
    (S.PENDING_REVIEW, S.APPROVED): Role.PHARMACIST,
    (S.PENDING_REVIEW, S.REJECTED): Role.PHARMACIST,
    (S.REJECTED, S.PENDING_REVIEW): Role.CUSTOMER,  # uploads a corrected prescription
    (S.APPROVED, S.PAID): Role.CUSTOMER,
    (S.READY_FOR_PAYMENT, S.PAID): Role.CUSTOMER,  # no controlled items in the order
    # Cash on delivery: same rule as paying by card, the order must be unlocked first.
    (S.APPROVED, S.CONFIRMED_COD): Role.CUSTOMER,
    (S.READY_FOR_PAYMENT, S.CONFIRMED_COD): Role.CUSTOMER,
    (S.PAID, S.SHIPPED): (P, A),
    (S.CONFIRMED_COD, S.SHIPPED): (P, A),
    (S.SHIPPED, S.DELIVERED): (P, A),
}


def initial_status(order: Order) -> OrderStatus:
    return S.AWAITING_PRESCRIPTION if order.requires_prescription else S.READY_FOR_PAYMENT


def can_pay(order: Order) -> bool:
    return (order.status, S.PAID) in ALLOWED


def transition(db: Session, order: Order, new_status: OrderStatus, user: User, detail: str | None = None) -> None:
    """Move `order` to `new_status`, or raise 403/409. Does not commit: the caller commits,
    so the status change, related updates and the audit entry are saved together or not at all."""
    required = ALLOWED.get((order.status, new_status))
    if required is None:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Order cannot go from {order.status.value} to {new_status.value}")
    roles = required if isinstance(required, tuple) else (required,)
    if user.role not in roles:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role cannot perform this transition")
    if user.role == Role.CUSTOMER and order.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    # A pharmacist may only act on orders placed with their own verified pharmacy.
    if user.role == Role.PHARMACIST and order.pharmacy is not None and (
            order.pharmacy.owner_id != user.id or order.pharmacy.status != PharmacyStatus.APPROVED):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    if new_status in (S.APPROVED, S.REJECTED) and order.prescription is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Order has no uploaded prescription")

    old = order.status
    order.status = new_status
    log_action(db, user, f"{old.value}->{new_status.value}", "order", order.id, detail)
