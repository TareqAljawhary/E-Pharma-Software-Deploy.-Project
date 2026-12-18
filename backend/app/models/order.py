from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, Enum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import OrderStatus, PaymentMethod


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, native_enum=False, length=30, create_constraint=True), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Delivery address (Türkiye only)
    shipping_name: Mapped[str | None] = mapped_column(String(120))
    shipping_phone: Mapped[str | None] = mapped_column(String(20))
    shipping_city: Mapped[str | None] = mapped_column(String(40))
    shipping_district: Mapped[str | None] = mapped_column(String(60))
    shipping_address: Mapped[str | None] = mapped_column(String(300))

    # Payment (simulated). Only the card brand and last 4 digits are kept, never the full number or CVV.
    payment_method: Mapped[PaymentMethod | None] = mapped_column(
        Enum(PaymentMethod, native_enum=False, length=20, create_constraint=True))
    card_brand: Mapped[str | None] = mapped_column(String(20))
    card_last4: Mapped[str | None] = mapped_column(String(4))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime)

    # Expected delivery window, fixed when the order is paid/confirmed (before that it is calculated live).
    delivery_earliest: Mapped[date | None] = mapped_column(Date)
    delivery_latest: Mapped[date | None] = mapped_column(Date)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime)

    # Marketplace: every order belongs to one pharmacy. A cart with products from several
    # pharmacies is split into one order per pharmacy at checkout.
    pharmacy_id: Mapped[int | None] = mapped_column(ForeignKey("pharmacies.id"), index=True)
    # Platform commission, fixed when the customer pays (so later rate changes don't alter old orders).
    commission_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    commission_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    # Delivery fee charged to the customer, fixed at checkout (0 = free delivery). It goes to E-Pharma,
    # which collects the products from the pharmacy and ships them; the commission is on the products only.
    delivery_fee: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    pharmacy: Mapped["Pharmacy | None"] = relationship()  # noqa: F821
    customer: Mapped["User"] = relationship()  # noqa: F821
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    prescription: Mapped["Prescription | None"] = relationship(back_populates="order")  # noqa: F821

    @property
    def requires_prescription(self) -> bool:
        return any(item.product.is_controlled for item in self.items)

    @property
    def subtotal(self) -> Decimal:
        """The products only (what the pharmacy sold)."""
        return sum((item.unit_price * item.quantity for item in self.items), Decimal("0"))

    @property
    def total(self) -> Decimal:
        """What the customer pays: the products plus the delivery fee."""
        return self.subtotal + (self.delivery_fee or Decimal("0"))

    @property
    def pharmacy_name(self) -> str | None:
        return self.pharmacy.name if self.pharmacy else None

    @property
    def customer_name(self) -> str | None:
        return self.customer.full_name if self.customer else None

    @property
    def pharmacy_earning(self) -> Decimal | None:
        """What the pharmacy receives: its products minus the platform commission (the delivery fee is E-Pharma's)."""
        if self.commission_amount is None:
            return None
        return self.subtotal - self.commission_amount

    @property
    def order_type(self) -> str:
        return "prescription" if self.requires_prescription else "normal"

    @property
    def is_paid(self) -> bool:
        """Card orders are paid at checkout; cash-on-delivery orders when the courier delivers."""
        if self.payment_method == PaymentMethod.CARD:
            return True
        return self.payment_method == PaymentMethod.CASH_ON_DELIVERY and self.status == OrderStatus.DELIVERED

    @property
    def delivery_estimate(self):
        """Expected delivery window. Fixed once paid/confirmed; before that it is 'if you pay now'."""
        from app.services import delivery  # local import avoids a circular import

        if self.delivery_earliest and self.delivery_latest:
            return delivery.Estimate(self.delivery_earliest, self.delivery_latest,
                                     delivery.normalise_city(self.shipping_city), delivery.zone_of(self.shipping_city),
                                     self.order_type, "Fixed when the order was confirmed.")
        # Still waiting for the pharmacist? Count the review time too.
        waiting_review = self.status.value in ("AWAITING_PRESCRIPTION", "PENDING_REVIEW", "REJECTED")
        return delivery.estimate(self.shipping_city, "prescription" if waiting_review else "normal")


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="ck_order_items_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int]
    # Price at the time of purchase, so later price changes don't alter old orders.
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    order: Mapped[Order] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()  # noqa: F821

    @property
    def product_name(self) -> str | None:
        return self.product.name if self.product else None
