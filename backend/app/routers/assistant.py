"""AI medical assistant endpoint (FR9)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import Category, Product, User  # noqa: F401
from app.services.marketplace import offer_key, sellable_products
from app.schemas.assistant import AskIn, AskOut, AssistantStatus, ChatIn, ChatOut, SuggestedProduct
from app.services import ai_assistant

router = APIRouter(prefix="/assistant", tags=["AI assistant"])


@router.post("/ask", response_model=AskOut)
def ask(body: AskIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    product = db.get(Product, body.product_id)
    if product is None or not product.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    history = [ai_assistant.Turn(t.question, t.answer) for t in body.history]
    reply = ai_assistant.ask(product.name, product.leaflet_text, body.question,
                             is_controlled=product.is_controlled, history=history)
    return AskOut(answer=reply.answer, disclaimer=ai_assistant.DISCLAIMER,
                  is_emergency=reply.is_emergency, source=reply.source)


@router.get("/status", response_model=AssistantStatus)
def assistant_status():
    """Tells the frontend whether answers come from Claude or from the offline leaflet search."""
    return ai_assistant.status()


@router.post("/chat", response_model=ChatOut)
def chat(body: ChatIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Site-wide chat: general medicine questions, and suggestions from our catalogue."""
    rows, seen = [], {}
    for p in db.scalars(sellable_products().order_by(Product.price, Product.id)):
        key = offer_key(p.name)  # the same medicine from several pharmacies: suggest the cheapest once
        if key not in seen or (seen[key][0].stock_quantity <= 0 < p.stock_quantity):
            seen[key] = (p, p.category.name if p.category else None)
    rows = sorted(seen.values(), key=lambda r: r[0].id)
    catalogue = [ai_assistant.CatalogueItem(p.id, p.name, p.active_ingredient or "", cat or "", p.is_controlled,
                                            p.stock_quantity > 0, p.leaflet_text or "") for p, cat in rows]
    history = [ai_assistant.Turn(t.question, t.answer) for t in body.history]
    reply = ai_assistant.ask_general(catalogue, body.message, history)
    by_id = {p.id: p for p, _ in rows}
    products = [SuggestedProduct(id=p.id, name=p.name, price=float(p.price), image_url=p.image_url,
                                 is_controlled=p.is_controlled, in_stock=p.stock_quantity > 0)
                for p in (by_id[i] for i in reply.product_ids)]
    return ChatOut(answer=reply.answer, disclaimer=ai_assistant.GENERAL_DISCLAIMER,
                   is_emergency=reply.is_emergency, source=reply.source, products=products)
