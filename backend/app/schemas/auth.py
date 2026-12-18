from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import Role


def _clean_name(v: str) -> str:
    v = " ".join(v.split())  # remove extra spaces
    if len(v) < 2:
        raise ValueError("Please enter your full name")
    return v


class RegisterIn(BaseModel):
    """Public sign-up. There is NO role field: sign-up always makes a customer.
    Sending any extra field (like "role": "admin") is refused with a 422 error."""
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=72)

    _name = field_validator("full_name")(_clean_name)


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)

    _name = field_validator("full_name")(_clean_name)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # Plain str on output: stored e-mails were already checked on input, and the demo
    # accounts use the reserved .test domain, which EmailStr rejects (made /auth/me crash).
    email: str
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Role
