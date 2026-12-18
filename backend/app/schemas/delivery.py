from datetime import date

from pydantic import BaseModel, ConfigDict


class DeliveryEstimateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    earliest: date
    latest: date
    city: str | None
    zone: int
    order_type: str
    explanation: str
