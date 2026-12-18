from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import ImportStatus
from app.schemas.delivery import DeliveryEstimateOut
from app.services import delivery


class ImportRequestIn(BaseModel):
    medicine_name: str = Field(min_length=1, max_length=200)
    active_ingredient: str | None = Field(default=None, max_length=200)
    country_of_origin: str | None = Field(default=None, max_length=100)
    quantity: int = Field(default=1, gt=0, le=1000)
    notes: str | None = Field(default=None, max_length=2000)
    city: str | None = Field(default=None, description="Delivery province in Türkiye, e.g. Ankara")

    @field_validator("city")
    @classmethod
    def known_city(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        official = delivery.normalise_city(v)
        if official is None:
            raise ValueError("We only deliver inside Türkiye: choose one of the 81 provinces")
        return official


class ImportRequestOut(ImportRequestIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: ImportStatus
    admin_note: str | None
    created_at: datetime
    updated_at: datetime
    delivery_estimate: DeliveryEstimateOut | None


class ImportStatusUpdate(BaseModel):
    status: ImportStatus
    admin_note: str | None = Field(default=None, max_length=2000)
