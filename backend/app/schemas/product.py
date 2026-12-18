from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class CategoryOut(CategoryIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    active_ingredient: str = Field(min_length=1, max_length=200)
    category_id: int | None = None
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    stock_quantity: int = Field(ge=0)
    is_controlled: bool = False
    leaflet_text: str = ""
    leaflet_text_tr: str | None = None  # Turkish leaflet (optional)
    image_url: str | None = Field(default=None, max_length=500)
    image_credit: str | None = Field(default=None, max_length=300)
    # Admin only: which pharmacy sells it (a pharmacist always adds to their own pharmacy).
    pharmacy_id: int | None = None


class ProductUpdate(BaseModel):
    """Admin edit: send only the fields you want to change."""
    name: str | None = Field(default=None, min_length=1, max_length=200)
    active_ingredient: str | None = Field(default=None, min_length=1, max_length=200)
    category_id: int | None = None  # null = no category
    price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    stock_quantity: int | None = Field(default=None, ge=0)
    is_controlled: bool | None = None
    leaflet_text: str | None = None
    leaflet_text_tr: str | None = None  # null or "" = no Turkish leaflet
    is_active: bool | None = None
    image_url: str | None = Field(default=None, max_length=500)  # null = remove the photo
    image_credit: str | None = Field(default=None, max_length=300)

    # These columns can never be empty, so an explicit null is a mistake, not "clear it".
    _REQUIRED = ("name", "active_ingredient", "price", "stock_quantity", "is_controlled",
                 "leaflet_text", "is_active")

    @model_validator(mode="after")
    def no_null_for_required(self):
        for field in self._REQUIRED:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field.replace('_', ' ')} cannot be empty")
        return self


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    active_ingredient: str
    category_id: int | None
    price: Decimal
    stock_quantity: int
    is_controlled: bool
    is_active: bool
    image_url: str | None
    image_credit: str | None
    # Marketplace: who sells it
    pharmacy_id: int | None = None
    pharmacy_name: str | None = None
    pharmacy_city: str | None = None
    pharmacy_district: str | None = None
    pharmacy_latitude: float | None = None
    pharmacy_longitude: float | None = None


class CatalogueItemOut(ProductOut):
    """One medicine in the shop, Trendyol style: the best offer plus how many pharmacies sell it."""
    offer_count: int
    min_price: Decimal
    in_stock_offers: int
    total_stock: int
    offer_pharmacy_ids: list[int]


class ProductDetailOut(ProductOut):
    leaflet_text: str
    leaflet_text_tr: str | None = None
