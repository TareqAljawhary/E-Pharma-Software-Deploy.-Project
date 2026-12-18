from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import ImportStatus


class ImportRequest(Base):
    """A request for a rare or foreign medicine (FR8)."""

    __tablename__ = "import_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    medicine_name: Mapped[str] = mapped_column(String(200))
    active_ingredient: Mapped[str | None] = mapped_column(String(200))
    country_of_origin: Mapped[str | None] = mapped_column(String(100))
    quantity: Mapped[int] = mapped_column(default=1)
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ImportStatus] = mapped_column(
        Enum(ImportStatus, native_enum=False, length=20, create_constraint=True),
        default=ImportStatus.SUBMITTED,
        index=True,
    )
    admin_note: Mapped[str | None] = mapped_column(Text)
    # Delivery city (Türkiye), used for the expected delivery date
    city: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    @property
    def delivery_estimate(self):
        """Expected delivery window while the request is open (None once fulfilled or rejected)."""
        from app.services import delivery  # local import avoids a circular import

        if self.status in (ImportStatus.FULFILLED, ImportStatus.REJECTED):
            return None
        return delivery.estimate(self.city, "import", start=self.created_at)
