"""Pharmacist (seller) side of the marketplace.

1. A pharmacist applies: account + pharmacy details + map location + proof documents.
2. The pharmacy stays PENDING until an admin checks the documents and approves it.
3. Only then can the pharmacist sell: manage their own products, review prescriptions for
   their own orders, and see their earnings after the platform commission. E-Pharma ships the orders.
"""
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password, require_roles
from app.models import (Category, Order, OrderStatus, Pharmacy, PharmacyDocument, PharmacyStatus, Product, Role,
                        User)
from app.schemas.order import OrderOut
from app.schemas.pharmacy import EarningsOut, PharmacyIn, PharmacyOut
from app.schemas.product import ProductDetailOut, ProductIn, ProductUpdate
from app.services.audit import log_action
from app.services.documents import MAX_DOCUMENTS, safe_name, store_document, validate_document
from app.services.marketplace import SOLD_STATUSES, approved_pharmacy, commission_rate, money, pharmacy_of
from app.services.product_images import delete_uploaded_image, save_image, validate_image

router = APIRouter(prefix="/seller", tags=["seller (pharmacist)"])
pharmacist_only = require_roles(Role.PHARMACIST)


def _pharmacy_form(name, licence_number, phone, city, district, address, latitude, longitude) -> PharmacyIn:
    try:
        return PharmacyIn(name=name, licence_number=licence_number, phone=phone, city=city, district=district,
                          address=address, latitude=latitude, longitude=longitude)
    except ValidationError as e:
        msg = "; ".join(str(err["msg"]).removeprefix("Value error, ") for err in e.errors())
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, msg)


async def _add_documents(db: Session, pharmacy: Pharmacy, files: list[tuple[str, UploadFile | None]]) -> int:
    added = 0
    for kind, f in files:
        if f is None or not f.filename:
            continue
        if len(pharmacy.documents) >= MAX_DOCUMENTS:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"At most {MAX_DOCUMENTS} documents per pharmacy")
        data, mime, ext = await validate_document(f)
        pharmacy.documents.append(PharmacyDocument(kind=kind, original_name=safe_name(f.filename),
                                                   file_path=store_document(data, ext), mime_type=mime))
        added += 1
    return added


def _needs_proof(pharmacy: Pharmacy) -> None:
    kinds = {d.kind for d in pharmacy.documents}
    if not {"diploma", "licence"} <= kinds:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Upload your pharmacist diploma and your pharmacy's operating licence")


# ---- applying ----------------------------------------------------------------
@router.post("/register", response_model=PharmacyOut, status_code=status.HTTP_201_CREATED)
async def register_pharmacy(
    full_name: str = Form(..., min_length=2, max_length=120),
    email: str = Form(..., max_length=200),
    password: str = Form(..., min_length=8, max_length=72),
    name: str = Form(...), licence_number: str = Form(...), phone: str = Form(...), city: str = Form(...),
    district: str = Form(...), address: str = Form(...), latitude: float = Form(...), longitude: float = Form(...),
    diploma: UploadFile = File(..., description="Pharmacist diploma or certificate (PDF, PNG or JPG)"),
    licence: UploadFile = File(..., description="Pharmacy operating licence (PDF, PNG or JPG)"),
    other: list[UploadFile] | None = File(None, description="Optional extra proof"),
    db: Session = Depends(get_db),
):
    """Public: a pharmacist opens a store. The account can log in at once, but the store
    stays closed (PENDING) until an admin verifies the documents."""
    from pydantic import EmailStr, TypeAdapter  # noqa: PLC0415
    try:
        email = TypeAdapter(EmailStr).validate_python(email.strip()).lower()
    except ValidationError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Enter a valid e-mail address")
    full_name = " ".join(full_name.split())
    info = _pharmacy_form(name, licence_number, phone, city, district, address, latitude, longitude)
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this e-mail already exists")

    user = User(email=email, full_name=full_name, password_hash=hash_password(password), role=Role.PHARMACIST)
    db.add(user)
    db.flush()
    pharmacy = Pharmacy(owner_id=user.id, status=PharmacyStatus.PENDING, **info.model_dump())
    db.add(pharmacy)
    await _add_documents(db, pharmacy, [("diploma", diploma), ("licence", licence)]
                         + [("other", f) for f in (other or [])])
    db.flush()
    log_action(db, user, "pharmacy.applied", "pharmacy", pharmacy.id)
    db.commit()
    return pharmacy


@router.get("/me", response_model=PharmacyOut | None)
def my_pharmacy(db: Session = Depends(get_db), user: User = Depends(pharmacist_only)):
    """Your pharmacy and its verification status (null if you have not applied yet)."""
    return pharmacy_of(db, user)


@router.post("/apply", response_model=PharmacyOut)
async def apply(
    name: str = Form(...), licence_number: str = Form(...), phone: str = Form(...), city: str = Form(...),
    district: str = Form(...), address: str = Form(...), latitude: float = Form(...), longitude: float = Form(...),
    diploma: UploadFile | None = File(None), licence: UploadFile | None = File(None),
    other: list[UploadFile] | None = File(None),
    db: Session = Depends(get_db), user: User = Depends(pharmacist_only),
):
    """Apply (pharmacist account made by an admin) or apply again after a rejection.
    The pharmacy goes back to PENDING for an admin to check."""
    info = _pharmacy_form(name, licence_number, phone, city, district, address, latitude, longitude)
    pharmacy = pharmacy_of(db, user)
    if pharmacy is None:
        pharmacy = Pharmacy(owner_id=user.id, **info.model_dump())
        db.add(pharmacy)
    elif pharmacy.status in (PharmacyStatus.REJECTED, PharmacyStatus.PENDING):
        for field, value in info.model_dump().items():
            setattr(pharmacy, field, value)
    else:
        raise HTTPException(status.HTTP_409_CONFLICT, "Your pharmacy is already verified")
    await _add_documents(db, pharmacy, [("diploma", diploma), ("licence", licence)]
                         + [("other", f) for f in (other or [])])
    _needs_proof(pharmacy)
    pharmacy.status = PharmacyStatus.PENDING
    db.flush()
    log_action(db, user, "pharmacy.applied", "pharmacy", pharmacy.id)
    db.commit()
    return pharmacy


@router.get("/documents/{document_id}/file")
def my_document(document_id: int, db: Session = Depends(get_db), user: User = Depends(pharmacist_only)):
    doc = db.get(PharmacyDocument, document_id)
    if doc is None or doc.pharmacy.owner_id != user.id or not Path(doc.file_path).is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    return FileResponse(doc.file_path, media_type=doc.mime_type, filename=doc.original_name)


@router.patch("/pharmacy", response_model=PharmacyOut)
def update_store(phone: str | None = Form(None), district: str | None = Form(None),
                 address: str | None = Form(None), latitude: float | None = Form(None),
                 longitude: float | None = Form(None),
                 db: Session = Depends(get_db), pharmacy: Pharmacy = Depends(approved_pharmacy),
                 user: User = Depends(pharmacist_only)):
    """A verified pharmacy can update its phone and location. Name and licence changes need a new check."""
    current = PharmacyIn.model_validate(pharmacy, from_attributes=True).model_dump()
    new = {k: v for k, v in dict(phone=phone, district=district, address=address,
                                 latitude=latitude, longitude=longitude).items() if v is not None}
    info = _pharmacy_form(**{**current, **new})
    for field in new:
        setattr(pharmacy, field, getattr(info, field))
    log_action(db, user, "pharmacy.updated", "pharmacy", pharmacy.id, ", ".join(new))
    db.commit()
    return pharmacy


# ---- own products ------------------------------------------------------------
def _own_product(db: Session, pharmacy: Pharmacy, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None or product.pharmacy_id != pharmacy.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


def _check_category(db: Session, category_id: int | None) -> None:
    if category_id is not None and db.get(Category, category_id) is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This category does not exist")


@router.get("/products", response_model=list[ProductDetailOut])
def my_products(db: Session = Depends(get_db), pharmacy: Pharmacy = Depends(approved_pharmacy)):
    return db.scalars(select(Product).where(Product.pharmacy_id == pharmacy.id).order_by(Product.name)).all()


@router.post("/products", response_model=ProductDetailOut, status_code=201)
def add_product(body: ProductIn, db: Session = Depends(get_db), pharmacy: Pharmacy = Depends(approved_pharmacy),
                user: User = Depends(pharmacist_only)):
    _check_category(db, body.category_id)
    data = body.model_dump()
    data["pharmacy_id"] = pharmacy.id  # always your own store
    product = Product(**data)
    db.add(product)
    db.flush()
    log_action(db, user, "CREATE", "product", product.id, f"pharmacy={pharmacy.id}")
    db.commit()
    return product


@router.patch("/products/{product_id}", response_model=ProductDetailOut)
def edit_product(product_id: int, body: ProductUpdate, db: Session = Depends(get_db),
                 pharmacy: Pharmacy = Depends(approved_pharmacy), user: User = Depends(pharmacist_only)):
    product = _own_product(db, pharmacy, product_id)
    changes = body.model_dump(exclude_unset=True)
    if "category_id" in changes:
        _check_category(db, changes["category_id"])
    old_image = product.image_url
    for field, value in changes.items():
        setattr(product, field, value)
    log_action(db, user, "UPDATE", "product", product.id, detail=", ".join(changes))
    db.commit()
    if "image_url" in changes and changes["image_url"] != old_image:
        delete_uploaded_image(old_image)
    return product


@router.post("/products/{product_id}/image", response_model=ProductDetailOut)
async def product_image(product_id: int, file: UploadFile = File(...),
                        image_credit: str | None = Form(None, max_length=300), db: Session = Depends(get_db),
                        pharmacy: Pharmacy = Depends(approved_pharmacy), user: User = Depends(pharmacist_only)):
    product = _own_product(db, pharmacy, product_id)
    data, ext = await validate_image(file)
    old_image = product.image_url
    product.image_url = save_image(data, ext)
    product.image_credit = (image_credit or "").strip() or None
    log_action(db, user, "UPLOAD_IMAGE", "product", product.id)
    db.commit()
    delete_uploaded_image(old_image)
    return product


@router.delete("/products/{product_id}/image", response_model=ProductDetailOut)
def remove_image(product_id: int, db: Session = Depends(get_db), pharmacy: Pharmacy = Depends(approved_pharmacy),
                 user: User = Depends(pharmacist_only)):
    product = _own_product(db, pharmacy, product_id)
    old_image = product.image_url
    product.image_url = product.image_credit = None
    log_action(db, user, "REMOVE_IMAGE", "product", product.id)
    db.commit()
    delete_uploaded_image(old_image)
    return product


# ---- own orders ----------------------------------------------------------------
def _own_order(db: Session, pharmacy: Pharmacy, order_id: int) -> Order:
    order = db.get(Order, order_id)
    if order is None or order.pharmacy_id != pharmacy.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order


@router.get("/orders", response_model=list[OrderOut])
def my_orders(status_filter: OrderStatus | None = Query(None, alias="status"), db: Session = Depends(get_db),
              pharmacy: Pharmacy = Depends(approved_pharmacy)):
    stmt = select(Order).where(Order.pharmacy_id == pharmacy.id).order_by(Order.id.desc())
    if status_filter is not None:
        stmt = stmt.where(Order.status == status_filter)
    return db.scalars(stmt).all()


# Shipping: E-Pharma collects the products from the pharmacy and ships them itself (like Trendyol),
# so only an admin marks an order shipped or delivered (/admin/orders/{id}/ship, /deliver).


@router.get("/earnings", response_model=EarningsOut)
def earnings(db: Session = Depends(get_db), pharmacy: Pharmacy = Depends(approved_pharmacy)):
    """Sales of your pharmacy, the platform's commission and what you receive."""
    sold = db.scalars(select(Order).where(Order.pharmacy_id == pharmacy.id,
                                          Order.status.in_(SOLD_STATUSES))).all()
    sales = sum((o.subtotal for o in sold), Decimal("0"))
    commission = sum((o.commission_amount or Decimal("0") for o in sold), Decimal("0"))
    count = lambda *s: db.scalar(select(func.count()).select_from(Order).where(  # noqa: E731
        Order.pharmacy_id == pharmacy.id, Order.status.in_(s))) or 0
    return EarningsOut(commission_rate=commission_rate(db), orders=len(sold),
                       items_sold=sum(i.quantity for o in sold for i in o.items),
                       sales=money(sales), commission=money(commission), payout=money(sales - commission),
                       open_orders=count("PAID", "CONFIRMED_COD", "SHIPPED"),
                       waiting_prescriptions=count("PENDING_REVIEW"))
