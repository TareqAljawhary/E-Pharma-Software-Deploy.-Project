import re
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import PharmacyStatus
from app.services import delivery


def turkish_phone(v: str) -> str:
    digits = re.sub(r"[\s()-]", "", v)
    m = re.fullmatch(r"(?:\+?90|0)?([2-5]\d{9})", digits)
    if not m:
        raise ValueError("Enter a Turkish phone number, e.g. 0212 123 45 67")
    return "0" + m.group(1)


def official_city(v: str) -> str:
    city = delivery.normalise_city(v)
    if city is None:
        raise ValueError("Choose one of the 81 provinces of Türkiye")
    return city


class PharmacyIn(BaseModel):
    """The store details a pharmacist sends with the application (and can edit later)."""
    name: str = Field(min_length=3, max_length=150)
    licence_number: str = Field(min_length=3, max_length=60)
    phone: str
    city: str
    district: str = Field(min_length=2, max_length=60)
    address: str = Field(min_length=5, max_length=300)
    # Inside Türkiye (roughly), picked on the map.
    latitude: float = Field(ge=35.5, le=42.5)
    longitude: float = Field(ge=25.5, le=45.0)

    _phone = field_validator("phone")(turkish_phone)
    _city = field_validator("city")(official_city)

    @field_validator("name", "licence_number", "district", "address")
    @classmethod
    def tidy(cls, v: str) -> str:
        return " ".join(v.split())


class PharmacyPublicOut(BaseModel):
    """What customers see about a verified pharmacy."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str
    city: str
    district: str
    address: str
    latitude: float
    longitude: float
    owner_name: str | None
    product_count: int = 0


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    original_name: str
    mime_type: str
    uploaded_at: datetime


class PharmacyOut(BaseModel):
    """Full details: for the pharmacist who owns it and for admins."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int | None
    owner_name: str | None
    owner_email: str | None
    name: str
    licence_number: str
    phone: str
    city: str
    district: str
    address: str
    latitude: float
    longitude: float
    status: PharmacyStatus
    admin_note: str | None
    created_at: datetime
    reviewed_at: datetime | None
    documents: list[DocumentOut]


class PharmacyDecisionIn(BaseModel):
    status: PharmacyStatus
    note: str | None = Field(default=None, max_length=1000)


class CommissionIn(BaseModel):
    rate: Decimal = Field(ge=0, le=50, max_digits=5, decimal_places=2,
                          description="Percent of each sale the platform keeps, e.g. 15")


class CommissionOut(BaseModel):
    rate: Decimal


class DeliveryFeeIn(BaseModel):
    fee: Decimal = Field(ge=0, le=1000, max_digits=7, decimal_places=2, description="Delivery fee in TL, e.g. 49.90")
    free_over: Decimal = Field(ge=0, le=100000, max_digits=9, decimal_places=2,
                               description="Carts of this amount or more get free delivery, e.g. 500")


class DeliveryFeeOut(BaseModel):
    fee: Decimal
    free_over: Decimal


class PharmacySalesOut(BaseModel):
    pharmacy_id: int
    pharmacy_name: str
    status: PharmacyStatus
    orders: int
    items_sold: int
    sales: Decimal
    commission: Decimal
    payout: Decimal


class SalesSummaryOut(BaseModel):
    commission_rate: Decimal
    orders: int
    sales: Decimal
    commission: Decimal
    payout: Decimal
    delivery_fees: Decimal = Decimal("0.00")  # paid by customers to E-Pharma
    pharmacies: list[PharmacySalesOut]


class EarningsOut(BaseModel):
    commission_rate: Decimal
    orders: int
    items_sold: int
    sales: Decimal
    commission: Decimal
    payout: Decimal
    open_orders: int
    waiting_prescriptions: int
