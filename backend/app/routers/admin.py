"""Admin: categories, products (view only), accounts, import requests, shipping, audit log (FR10).

Products belong to their pharmacy: only that pharmacy changes them (/seller/products).
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password, require_roles
from app.models import AuditLog, Category, ImportRequest, Order, OrderStatus, Product, Role, User
from app.schemas.admin import AuditLogOut, PharmacistIn, UserAdminOut, UserCreateIn, UserUpdateIn
from app.schemas.auth import UserOut
from app.schemas.import_request import ImportRequestOut, ImportStatusUpdate
from app.schemas.order import OrderOut
from app.schemas.product import CategoryIn, CategoryOut, ProductDetailOut
from app.services.audit import log_action
from app.services.order_workflow import transition

admin_only = require_roles(Role.ADMIN)
router = APIRouter(prefix="/admin", tags=["admin"])


# ---- catalogue -------------------------------------------------------------
@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(body: CategoryIn, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    cat = Category(name=body.name)
    db.add(cat)
    db.flush()
    log_action(db, user, "CREATE", "category", cat.id)
    db.commit()
    return cat


def _get_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


@router.get("/products", response_model=list[ProductDetailOut])
def all_products(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    """Every product, including hidden ones, with the leaflet text (for the edit form)."""
    return db.scalars(select(Product).order_by(Product.name)).all()


# Admins can see every product (GET /admin/products) but not change them: a product belongs to its
# pharmacy, and only that pharmacy edits it (/seller/products). The admin's tool is to suspend a pharmacy.


# ---- pharmacist accounts ---------------------------------------------------
@router.post("/pharmacists", response_model=UserOut, status_code=201)
def create_pharmacist(body: PharmacistIn, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this e-mail already exists")
    ph = User(email=email, full_name=body.full_name, password_hash=hash_password(body.password),
              role=Role.PHARMACIST)
    db.add(ph)
    db.flush()
    log_action(db, user, "CREATE_PHARMACIST", "user", ph.id)
    db.commit()
    return ph


@router.post("/pharmacists/{user_id}/deactivate", response_model=UserOut)
def deactivate_pharmacist(user_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    ph = db.get(User, user_id)
    if ph is None or ph.role != Role.PHARMACIST:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pharmacist not found")
    ph.is_active = False
    log_action(db, user, "DEACTIVATE_PHARMACIST", "user", ph.id)
    db.commit()
    return ph


# ---- all user accounts and roles ---------------------------------------------
# Only an admin can give the pharmacist or admin role. Public sign-up always makes customers.
def _active_admins(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(User)
                     .where(User.role == Role.ADMIN, User.is_active.is_(True))) or 0


@router.get("/users", response_model=list[UserAdminOut])
def list_users(role: Role | None = None, q: str | None = Query(default=None, max_length=100),
               db: Session = Depends(get_db), _: User = Depends(admin_only)):
    stmt = select(User).order_by(User.role, User.full_name)
    if role:
        stmt = stmt.where(User.role == role)
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(func.lower(User.full_name).like(like), func.lower(User.email).like(like)))
    return db.scalars(stmt).all()


@router.post("/users", response_model=UserAdminOut, status_code=201)
def create_user(body: UserCreateIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    email = body.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this e-mail already exists")
    u = User(email=email, full_name=" ".join(body.full_name.split()),
             password_hash=hash_password(body.password), role=body.role)
    db.add(u)
    db.flush()
    log_action(db, admin, "user.created", "user", u.id, f"role={body.role.value}")
    db.commit()
    return u


@router.patch("/users/{user_id}", response_model=UserAdminOut)
def update_user(user_id: int, body: UserUpdateIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if u.id == admin.id and ((body.role is not None and body.role != Role.ADMIN) or body.is_active is False):
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "You can't remove your own admin role or deactivate yourself. Ask another admin.")
    loses_admin = u.role == Role.ADMIN and u.is_active and (
        (body.role is not None and body.role != Role.ADMIN) or body.is_active is False)
    if loses_admin and _active_admins(db) <= 1:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "There must always be at least one active admin.")

    changes = []
    if body.role is not None and body.role != u.role:
        changes.append(f"role {u.role.value} -> {body.role.value}")
        u.role = body.role
    if body.is_active is not None and body.is_active != u.is_active:
        changes.append("activated" if body.is_active else "deactivated")
        u.is_active = body.is_active
    if changes:
        log_action(db, admin, "user.updated", "user", u.id, ", ".join(changes))
        db.commit()
    return u


# ---- import requests -------------------------------------------------------
@router.get("/import-requests", response_model=list[ImportRequestOut])
def all_import_requests(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return db.scalars(select(ImportRequest).order_by(ImportRequest.id.desc())).all()


@router.patch("/import-requests/{request_id}", response_model=ImportRequestOut)
def update_import_request(request_id: int, body: ImportStatusUpdate, db: Session = Depends(get_db),
                          user: User = Depends(admin_only)):
    req = db.get(ImportRequest, request_id)
    if req is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Request not found")
    old = req.status
    req.status, req.admin_note = body.status, body.admin_note
    log_action(db, user, f"{old.value}->{body.status.value}", "import_request", req.id, body.admin_note)
    db.commit()
    return req


# ---- orders ----------------------------------------------------------------
@router.get("/orders", response_model=list[OrderOut])
def all_orders(status_filter: OrderStatus | None = Query(None, alias="status"), limit: int = Query(100, le=500),
               pharmacy_id: int | None = None, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    """Every order of every pharmacy, newest first. Filter with ?status=PAID or ?pharmacy_id=2."""
    stmt = select(Order).order_by(Order.id.desc()).limit(limit)
    if status_filter is not None:
        stmt = stmt.where(Order.status == status_filter)
    if pharmacy_id is not None:
        stmt = stmt.where(Order.pharmacy_id == pharmacy_id)
    return db.scalars(stmt).all()


@router.post("/orders/{order_id}/ship", response_model=OrderOut)
def ship_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    """E-Pharma received the products from the pharmacy and sends them to the customer (like Trendyol)."""
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    transition(db, order, OrderStatus.SHIPPED, user)
    db.commit()
    return order


@router.post("/orders/{order_id}/deliver", response_model=OrderOut)
def deliver_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    """The courier delivered it. For cash on delivery this also means the customer has paid."""
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    transition(db, order, OrderStatus.DELIVERED, user)
    order.delivered_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return order


# ---- audit log -------------------------------------------------------------
@router.get("/audit-logs", response_model=list[AuditLogOut])
def audit_logs(limit: int = Query(100, le=500), offset: int = 0, db: Session = Depends(get_db),
               _: User = Depends(admin_only)):
    return db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit).offset(offset)).all()
