from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_products_price_non_negative"),
        CheckConstraint("stock_quantity >= 0", name="ck_products_stock_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    active_ingredient: Mapped[str] = mapped_column(String(200), index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    stock_quantity: Mapped[int] = mapped_column(default=0)
    # Drives the prescription-locking workflow.
    is_controlled: Mapped[bool] = mapped_column(Boolean, default=False)
    # Grounding text for the AI assistant.
    leaflet_text: Mapped[str] = mapped_column(Text, default="")
    # The same leaflet in Turkish, shown when the site is in TR (optional; English is shown if empty).
    leaflet_text_tr: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Product photo (a web address) and who took it. Freely licensed photos need a credit line.
    image_url: Mapped[str | None] = mapped_column(String(500))
    image_credit: Mapped[str | None] = mapped_column(String(300))

    # Marketplace: the pharmacy that sells this product (its own price and stock).
    pharmacy_id: Mapped[int | None] = mapped_column(ForeignKey("pharmacies.id"), index=True)

    category: Mapped[Category | None] = relationship()
    pharmacy: Mapped["Pharmacy | None"] = relationship()  # noqa: F821

    @property
    def pharmacy_name(self) -> str | None:
        return self.pharmacy.name if self.pharmacy else None

    @property
    def pharmacy_district(self) -> str | None:
        return self.pharmacy.district if self.pharmacy else None

    @property
    def pharmacy_city(self) -> str | None:
        return self.pharmacy.city if self.pharmacy else None

    @property
    def pharmacy_latitude(self) -> float | None:
        return self.pharmacy.latitude if self.pharmacy else None

    @property
    def pharmacy_longitude(self) -> float | None:
        return self.pharmacy.longitude if self.pharmacy else None
