from pydantic import BaseModel, Field


class TurnIn(BaseModel):
    """An earlier question and answer in the same chat (for follow-up questions)."""
    question: str = Field(max_length=1000)
    answer: str = Field(max_length=4000)


class AskIn(BaseModel):
    product_id: int
    question: str = Field(min_length=2, max_length=1000)
    # Optional: the last few questions/answers of this chat, oldest first.
    history: list[TurnIn] = Field(default_factory=list, max_length=10)


class AskOut(BaseModel):
    answer: str
    disclaimer: str
    is_emergency: bool
    # "ai" = answered by Claude, "offline" = leaflet quote (no AI), "safety_rule" = fixed safe reply
    source: str


class AssistantStatus(BaseModel):
    mode: str  # "ai" (Claude is used) or "offline" (no key: leaflet quotes only)
    model: str | None


class ChatIn(BaseModel):
    """Site-wide chat (the bubble on every page)."""
    message: str = Field(min_length=2, max_length=1000)
    history: list[TurnIn] = Field(default_factory=list, max_length=10)


class SuggestedProduct(BaseModel):
    id: int
    name: str
    price: float
    image_url: str | None
    is_controlled: bool
    in_stock: bool


class ChatOut(BaseModel):
    answer: str
    disclaimer: str
    is_emergency: bool
    source: str
    products: list[SuggestedProduct]
