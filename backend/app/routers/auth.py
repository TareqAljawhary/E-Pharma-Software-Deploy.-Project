import logging

from fastapi import APIRouter, Depends, Form, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.models import Role, User
from app.schemas.auth import PasswordChange, ProfileUpdate, RegisterIn, TokenOut, UserOut
from app.core.observability import BUSINESS_EVENTS
from app.services.audit import log_action

logger = logging.getLogger("epharma.auth")

router = APIRouter(prefix="/auth", tags=["auth"])

# The customer website and the E-Pharma Panel (pharmacists and admins) are separate apps with separate logins.
PORTAL_ROLES = {"shop": {Role.CUSTOMER}, "panel": {Role.PHARMACIST, Role.ADMIN}}
PORTAL_REFUSAL = {
    "shop": "This is the customer website. Pharmacists and admins log in on the E-Pharma Panel.",
    "panel": "The E-Pharma Panel is for pharmacists and admins. Customers log in on the shop website.",
}


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    """Public sign-up always creates a customer. Pharmacists are created by an admin."""
    email = body.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this e-mail already exists")
    user = User(email=email, full_name=body.full_name,
                password_hash=hash_password(body.password), role=Role.CUSTOMER)
    db.add(user)
    db.commit()
    return user


@router.post("/login", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), remember: bool = Form(False),
          portal: str | None = Form(None), db: Session = Depends(get_db)):
    """OAuth2 form login: send `username` (the e-mail) and `password` as form fields.

    Optional form field `remember=true` ("Keep me logged in") makes the login last REMEMBER_ME_DAYS days.
    Optional form field `portal` says which app is logging in:
      - `shop`: the customer website, only customers may log in there;
      - `panel`: the E-Pharma Panel, only pharmacists and admins may log in there.
    Without it any role may log in (used by the API docs and the tests).
    """
    user = db.scalar(select(User).where(User.email == form.username.strip().lower()))
    if user is None or not verify_password(form.password, user.password_hash):
        BUSINESS_EVENTS.labels("LOGIN_FAILED").inc()
        logger.warning("Failed login attempt", extra={"portal": portal, "known_user": user is not None})
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong e-mail or password")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been deactivated")
    if portal is not None:
        allowed = PORTAL_ROLES.get(portal)
        if allowed is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "portal must be 'shop' or 'panel'")
        if user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, PORTAL_REFUSAL[portal])
    BUSINESS_EVENTS.labels("LOGIN").inc()
    logger.info("User #%s logged in", user.id, extra={"user_id": user.id, "role": user.role.value, "portal": portal})
    return TokenOut(access_token=create_access_token(user, remember=remember), role=user.role)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(body: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Change your own name (shown in the header)."""
    user.full_name = body.full_name
    db.commit()
    return user


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: PasswordChange, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Your current password is not correct")
    if body.current_password == body.new_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The new password must be different")
    user.password_hash = hash_password(body.new_password)
    log_action(db, user, "user.password_changed", "user", user.id)
    db.commit()
