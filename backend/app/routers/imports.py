"""Rare and foreign medicine requests, customer side (FR8)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import ImportRequest, Role, User
from app.schemas.import_request import ImportRequestIn, ImportRequestOut
from app.services.audit import log_action

router = APIRouter(prefix="/import-requests", tags=["import requests"])
customer_only = require_roles(Role.CUSTOMER)


@router.post("", response_model=ImportRequestOut, status_code=status.HTTP_201_CREATED)
def create_request(body: ImportRequestIn, db: Session = Depends(get_db), user: User = Depends(customer_only)):
    req = ImportRequest(user_id=user.id, **body.model_dump())
    db.add(req)
    db.flush()
    log_action(db, user, "SUBMITTED", "import_request", req.id)
    db.commit()
    return req


@router.get("", response_model=list[ImportRequestOut])
def my_requests(db: Session = Depends(get_db), user: User = Depends(customer_only)):
    stmt = select(ImportRequest).where(ImportRequest.user_id == user.id).order_by(ImportRequest.id.desc())
    return db.scalars(stmt).all()


@router.get("/{request_id}", response_model=ImportRequestOut)
def get_request(request_id: int, db: Session = Depends(get_db), user: User = Depends(customer_only)):
    req = db.get(ImportRequest, request_id)
    if req is None or req.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Request not found")
    return req
