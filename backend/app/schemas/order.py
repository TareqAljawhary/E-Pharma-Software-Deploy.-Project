import re
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models import OrderStatus, PaymentMethod, PrescriptionStatus
from app.schemas.delivery import DeliveryEstimateOut
from app.services import delivery, payment


class CartItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=100)


class ShippingIn(BaseModel):
    """Delivery address inside Türkiye."""
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(description="Turkish phone number, e.g. 0532 123 45 67")
    city: str = Field(description="One of the 81 provinces, e.g. İstanbul (see GET /delivery/cities)")
    district: str = Field(min_length=2, max_length=60, description="İlçe, e.g. Kadıköy")
    address: str = Field(min_length=5, max_length=300, description="Street, building, flat")

    @field_validator("phone")
    @classmethod
    def turkish_phone(cls, v: str) -> str:
        digits = re.sub(r"[\s()-]", "", v)
        m = re.fullmatch(r"(?:\+?90|0)?([2-5]\d{9})", digits)
        if not m:
            raise ValueError("Enter a Turkish phone number, e.g. 0532 123 45 67")
        return "0" + m.group(1)

    @field_validator("city")
    @classmethod
    def known_city(cls, v: str) -> str:
        official = delivery.normalise_city(v)
        if official is None:
            raise ValueError("We only deliver inside Türkiye: choose one of the 81 provinces")
        return official


class CheckoutIn(BaseModel):
    """The cart is kept in the frontend; checkout sends its items here."""
    items: list[CartItemIn] = Field(min_length=1)
    # Optional so older clients still work; without it the delivery estimate uses the slowest zone.
    shipping: ShippingIn | None = None


class CardIn(BaseModel):
    """Simulated card form. Checked, then thrown away: only brand + last 4 digits are stored."""
    holder_name: str = Field(min_length=2, max_length=120)
    number: str = Field(description="Test card: 4242 4242 4242 4242")
    expiry_month: int
    expiry_year: int = Field(description="e.g. 28 or 2028")
    cvv: str

    @field_validator("number")
    @classmethod
    def valid_number(cls, v: str) -> str:
        return payment.check_number(v)

    @field_validator("cvv")
    @classmethod
    def valid_cvv(cls, v: str) -> str:
        if not re.fullmatch(r"\d{3,4}", v.strip()):
            raise ValueError("CVV must be 3 or 4 digits")
        return v.strip()

    @model_validator(mode="after")
    def not_expired(self):
        payment.check_expiry(self.expiry_month, self.expiry_year)
        return self


class PaymentIn(BaseModel):
    method: Literal["CARD", "CASH_ON_DELIVERY"]
    card: CardIn | None = None

    @model_validator(mode="after")
    def card_needed(self):
        if self.method == "CARD" and self.card is None:
            raise ValueError("Card details are required for card payment")
        return self


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    product_name: str | None = None
    quantity: int
    unit_price: Decimal


class PrescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    mime_type: str
    status: PrescriptionStatus
    review_note: str | None
    uploaded_at: datetime
    reviewed_at: datetime | None


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    customer_name: str | None = None
    status: OrderStatus
    requires_prescription: bool
    subtotal: Decimal  # the products
    delivery_fee: Decimal | None = None  # 0 = free delivery
    total: Decimal  # what the customer pays: subtotal + delivery fee
    created_at: datetime
    items: list[OrderItemOut]
    prescription: PrescriptionOut | None
    # delivery
    shipping_name: str | None
    shipping_phone: str | None
    shipping_city: str | None
    shipping_district: str | None
    shipping_address: str | None
    delivery_estimate: DeliveryEstimateOut
    delivered_at: datetime | None
    # payment
    payment_method: PaymentMethod | None
    card_brand: str | None
    card_last4: str | None
    is_paid: bool
    # marketplace
    pharmacy_id: int | None = None
    pharmacy_name: str | None = None
    commission_rate: Decimal | None = None
    commission_amount: Decimal | None = None
    pharmacy_earning: Decimal | None = None


class ReviewIn(BaseModel):
    approve: bool
    note: str | None = Field(default=None, max_length=1000)
