from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import Role


class PharmacistIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=72)


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: int | None
    action: str
    entity: str
    entity_id: int | None
    detail: str | None
    created_at: datetime


class UserCreateIn(BaseModel):
    """Admin creates an account with any role (customer, pharmacist or admin)."""
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=72)
    role: Role = Role.PHARMACIST


class UserUpdateIn(BaseModel):
    """Admin changes a user's role and/or turns the account on or off."""
    role: Role | None = None
    is_active: bool | None = None


class UserAdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime | None = None
