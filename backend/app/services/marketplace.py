"""Marketplace rules: verified pharmacies, the platform commission, and upgrading old data."""
from decimal import ROUND_HALF_UP, Decimal

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import Order, Pharmacy, PharmacyStatus, PlatformSetting, Product, Role, User
from app.models.pharmacy import DEFAULT_COMMISSION

COMMISSION_KEY = "commission_rate"
# Delivery fee: E-Pharma ships every order. The fee is free when the cart reaches the free-delivery amount.
DELIVERY_FEE_KEY = "delivery_fee"
FREE_DELIVERY_KEY = "free_delivery_over"
DEFAULT_DELIVERY_FEE = Decimal("49.90")
DEFAULT_FREE_DELIVERY_OVER = Decimal("500.00")
SOLD_STATUSES = ("PAID", "CONFIRMED_COD", "SHIPPED", "DELIVERED")

# The pharmacy that receives products and orders from before the marketplace update.
HOUSE_PHARMACY = dict(
    name="Mehmet Nişantaşı Eczanesi", licence_number="34-ECZ-0001", phone="02122345678",
    city="İstanbul", district="Şişli", address="Abdi İpekçi Cd. 12, Nişantaşı",
    latitude=41.0507, longitude=28.9941,
)


def commission_rate(db: Session) -> Decimal:
    row = db.get(PlatformSetting, COMMISSION_KEY)
    return Decimal(row.value) if row else DEFAULT_COMMISSION


def set_commission_rate(db: Session, rate: Decimal) -> None:
    row = db.get(PlatformSetting, COMMISSION_KEY)
    if row is None:
        db.add(PlatformSetting(key=COMMISSION_KEY, value=str(rate)))
    else:
        row.value = str(rate)


def _setting(db: Session, key: str, default: Decimal) -> Decimal:
    row = db.get(PlatformSetting, key)
    return Decimal(row.value) if row else default


def _set(db: Session, key: str, value: Decimal) -> None:
    row = db.get(PlatformSetting, key)
    if row is None:
        db.add(PlatformSetting(key=key, value=str(value)))
    else:
        row.value = str(value)


def delivery_settings(db: Session) -> tuple[Decimal, Decimal]:
    """(fee, free_over): the delivery fee, and the cart amount from which delivery is free."""
    return (_setting(db, DELIVERY_FEE_KEY, DEFAULT_DELIVERY_FEE),
            _setting(db, FREE_DELIVERY_KEY, DEFAULT_FREE_DELIVERY_OVER))


def set_delivery_settings(db: Session, fee: Decimal, free_over: Decimal) -> None:
    _set(db, DELIVERY_FEE_KEY, fee)
    _set(db, FREE_DELIVERY_KEY, free_over)


def delivery_fee_for(db: Session, cart_amount: Decimal) -> Decimal:
    fee, free_over = delivery_settings(db)
    return Decimal("0.00") if cart_amount >= free_over else money(fee)


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def apply_commission(db: Session, order: Order) -> None:
    """Fix the commission when the customer pays or confirms cash on delivery."""
    rate = commission_rate(db)
    order.commission_rate = rate
    order.commission_amount = money(order.subtotal * rate / Decimal(100))


def pharmacy_of(db: Session, user: User) -> Pharmacy | None:
    return db.scalar(select(Pharmacy).where(Pharmacy.owner_id == user.id))


def approved_pharmacy(user: User = Depends(require_roles(Role.PHARMACIST)),
                      db: Session = Depends(get_db)) -> Pharmacy:
    """Route dependency: a pharmacist whose pharmacy an admin has verified.

    Until then the pharmacist can only see and complete their application."""
    pharmacy = pharmacy_of(db, user)
    if pharmacy is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "Register your pharmacy first. An admin must verify it before you can sell.")
    if pharmacy.status != PharmacyStatus.APPROVED:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "Your pharmacy is not verified yet. An admin must approve it before you can sell.")
    return pharmacy


OLD_HOUSE_NAMES = ("E-Pharma Nişantaşı Eczanesi",)


def tidy_demo_data(db: Session) -> int:
    """Small upgrades to existing databases (run at every start, changes nothing twice):
    - the house pharmacy's first name "E-Pharma Nişantaşı Eczanesi" becomes "Mehmet Nişantaşı Eczanesi";
    - the 15 built-in medicines get their Turkish leaflet, if the English leaflet was never edited."""
    from app.data.leaflets import LEAFLETS  # noqa: PLC0415
    from app.data.leaflets_tr import LEAFLETS_TR  # noqa: PLC0415
    changed = 0
    house = db.scalar(select(Pharmacy).where(Pharmacy.licence_number == HOUSE_PHARMACY["licence_number"]))
    if house is not None and house.name in OLD_HOUSE_NAMES:
        house.name = HOUSE_PHARMACY["name"]
        changed += 1
    for p in db.scalars(select(Product).where(Product.leaflet_text_tr.is_(None), Product.name.in_(LEAFLETS_TR))):
        if (p.leaflet_text or "").strip() == LEAFLETS.get(p.name, "").strip():
            p.leaflet_text_tr = LEAFLETS_TR[p.name]
            changed += 1
    if changed:
        db.commit()
    return changed


def ensure_house_pharmacy(db: Session) -> Pharmacy | None:
    """Old databases: products and orders from before the marketplace get a pharmacy.

    They move to one verified pharmacy run by the first pharmacist account, so nothing is lost."""
    orphan_product = db.scalar(select(Product.id).where(Product.pharmacy_id.is_(None)).limit(1))
    orphan_order = db.scalar(select(Order.id).where(Order.pharmacy_id.is_(None)).limit(1))
    if orphan_product is None and orphan_order is None:
        return None
    house = db.scalar(select(Pharmacy).where(Pharmacy.licence_number == HOUSE_PHARMACY["licence_number"]))
    if house is None:
        owners_taken = select(Pharmacy.owner_id).where(Pharmacy.owner_id.is_not(None))
        owner = db.scalar(select(User).where(User.role == Role.PHARMACIST, User.id.not_in(owners_taken))
                          .order_by((User.email == "pharmacist@epharma.test").desc(), User.id))
        house = Pharmacy(owner_id=owner.id if owner else None, status=PharmacyStatus.APPROVED,
                         admin_note="Created automatically for the products from before the marketplace.",
                         **HOUSE_PHARMACY)
        db.add(house)
        db.flush()
    for product in db.scalars(select(Product).where(Product.pharmacy_id.is_(None))):
        product.pharmacy_id = house.id
    for order in db.scalars(select(Order).where(Order.pharmacy_id.is_(None))):
        firsts = [i.product.pharmacy_id for i in order.items if i.product is not None]
        order.pharmacy_id = firsts[0] if firsts else house.id
    db.commit()
    return house


def sellable_products():
    """Active products whose pharmacy is verified (or, for very old data, has no pharmacy yet)."""
    from sqlalchemy import or_  # noqa: PLC0415
    return (select(Product).outerjoin(Pharmacy, Product.pharmacy_id == Pharmacy.id)
            .where(Product.is_active.is_(True),
                   or_(Product.pharmacy_id.is_(None), Pharmacy.status == PharmacyStatus.APPROVED)))


def is_sellable(product: Product | None) -> bool:
    if product is None or not product.is_active:
        return False
    return product.pharmacy is None or product.pharmacy.status == PharmacyStatus.APPROVED


def offer_key(name: str) -> str:
    """Products with the same name (any case/spacing) are the same medicine from different pharmacies."""
    return " ".join(name.lower().split())
