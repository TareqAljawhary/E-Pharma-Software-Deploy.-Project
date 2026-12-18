"""Marketplace: every pharmacist sells through their own pharmacy (store).

A pharmacy can only sell after an admin has checked the pharmacist's documents
(diploma, operating licence) and approved it. The platform keeps a commission on each sale.
"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import PharmacyStatus

DOCUMENT_KINDS = ("diploma", "licence", "other")


class Pharmacy(Base):
    __tablename__ = "pharmacies"

    id: Mapped[int] = mapped_column(primary_key=True)
    # The pharmacist who runs the store. One pharmacy per pharmacist.
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), unique=True)
    name: Mapped[str] = mapped_column(String(150))
    # Eczane ruhsat / GLN number from the operating licence.
    licence_number: Mapped[str] = mapped_column(String(60))
    phone: Mapped[str] = mapped_column(String(20))
    city: Mapped[str] = mapped_column(String(40))
    district: Mapped[str] = mapped_column(String(60))
    address: Mapped[str] = mapped_column(String(300))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    status: Mapped[PharmacyStatus] = mapped_column(
        Enum(PharmacyStatus, native_enum=False, length=20, create_constraint=True),
        default=PharmacyStatus.PENDING, index=True)
    admin_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)

    owner: Mapped["User | None"] = relationship()  # noqa: F821
    documents: Mapped[list["PharmacyDocument"]] = relationship(
        back_populates="pharmacy", cascade="all, delete-orphan", order_by="PharmacyDocument.id")

    @property
    def owner_name(self) -> str | None:
        return self.owner.full_name if self.owner else None

    @property
    def owner_email(self) -> str | None:
        return self.owner.email if self.owner else None

    @property
    def is_open(self) -> bool:
        return self.status == PharmacyStatus.APPROVED


class PharmacyDocument(Base):
    """A proof file (pharmacist diploma, pharmacy licence...). Private: only the owner and admins can open it."""
    __tablename__ = "pharmacy_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    pharmacy_id: Mapped[int] = mapped_column(ForeignKey("pharmacies.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    original_name: Mapped[str] = mapped_column(String(200))
    file_path: Mapped[str] = mapped_column(String(500))
    mime_type: Mapped[str] = mapped_column(String(50))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    pharmacy: Mapped[Pharmacy] = relationship(back_populates="documents")


class PlatformSetting(Base):
    """Simple key/value settings the admin can change, e.g. commission_rate = 15."""
    __tablename__ = "platform_settings"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[str] = mapped_column(String(200))


DEFAULT_COMMISSION = Decimal("15")
