from collections import OrderedDict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Category, Product
from app.schemas.product import CatalogueItemOut, CategoryOut, ProductDetailOut, ProductOut
from app.services.marketplace import is_sellable, offer_key, sellable_products

router = APIRouter(tags=["catalogue"])


def _filtered(q, category_id, controlled, pharmacy_id=None):
    stmt = sellable_products()
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Product.name.ilike(like), Product.active_ingredient.ilike(like)))
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if controlled is not None:
        stmt = stmt.where(Product.is_controlled.is_(controlled))
    if pharmacy_id is not None:
        stmt = stmt.where(Product.pharmacy_id == pharmacy_id)
    return stmt


@router.get("/products", response_model=list[ProductOut])
def list_products(
    q: str | None = Query(None, description="Search by name or active ingredient"),
    category_id: int | None = None,
    controlled: bool | None = None,
    pharmacy_id: int | None = Query(None, description="Only this pharmacy's products (its store page)"),
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """Every offer: the same medicine appears once per pharmacy that sells it."""
    stmt = _filtered(q, category_id, controlled, pharmacy_id)
    return db.scalars(stmt.order_by(Product.name, Product.price).limit(limit).offset(offset)).all()


@router.get("/catalogue", response_model=list[CatalogueItemOut])
def catalogue(
    q: str | None = Query(None, description="Search by name or active ingredient"),
    category_id: int | None = None,
    controlled: bool | None = None,
    db: Session = Depends(get_db),
):
    """The shop, Trendyol style: each medicine once, shown with its cheapest in-stock offer,
    the lowest price and how many pharmacies sell it."""
    offers = db.scalars(_filtered(q, category_id, controlled).order_by(Product.name, Product.price)).all()
    groups: "OrderedDict[str, list[Product]]" = OrderedDict()
    for p in offers:
        groups.setdefault(offer_key(p.name), []).append(p)
    items = []
    for group in groups.values():
        in_stock = [p for p in group if p.stock_quantity > 0]
        best = min(in_stock or group, key=lambda p: (p.price, p.id))
        data = ProductOut.model_validate(best).model_dump()
        items.append(CatalogueItemOut(
            **data, offer_count=len(group), min_price=min(p.price for p in (in_stock or group)),
            in_stock_offers=len(in_stock), total_stock=sum(p.stock_quantity for p in group),
            offer_pharmacy_ids=sorted({p.pharmacy_id for p in group if p.pharmacy_id is not None})))
    return items


@router.get("/products/{product_id}", response_model=ProductDetailOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not is_sellable(product):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


@router.get("/products/{product_id}/offers", response_model=list[ProductOut])
def product_offers(product_id: int, db: Session = Depends(get_db)):
    """Every verified pharmacy that sells this medicine, cheapest first (the product itself included)."""
    product = db.get(Product, product_id)
    if not is_sellable(product):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    key = offer_key(product.name)
    same = [p for p in db.scalars(sellable_products().where(Product.name.ilike(product.name.strip())))
            if offer_key(p.name) == key]
    if product not in same:
        same.append(product)
    return sorted(same, key=lambda p: (p.stock_quantity <= 0, p.price, p.id))


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.name)).all()
