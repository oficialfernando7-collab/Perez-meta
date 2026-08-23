from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------- Leads ----------------
class LeadCreate(BaseModel):
    name: str = ""
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    source: str = "manual"
    notes: str = ""


class LeadUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class LeadOut(ORMBase):
    id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    source: str
    status: str
    notes: str
    created_at: datetime


# ---------------- Calls ----------------
class CallWebhookIn(BaseModel):
    provider: Optional[str] = None
    external_call_id: Optional[str] = None
    lead_id: Optional[int] = None
    contact_name: Optional[str] = None
    phone_number: Optional[str] = None
    direction: Optional[str] = "outbound"
    duration_seconds: Optional[int] = 0
    transcript: Optional[str] = None
    summary: Optional[str] = None
    sentiment: Optional[str] = None
    outcome: Optional[str] = None
    recording_url: Optional[str] = None
    raw: Optional[dict[str, Any]] = None


class CallOut(ORMBase):
    id: int
    lead_id: Optional[int] = None
    provider: str
    external_call_id: Optional[str] = None
    phone_number: Optional[str] = None
    direction: str
    duration_seconds: int
    transcript: str
    summary: str
    sentiment: str
    outcome: str
    recording_url: str
    created_at: datetime


# ---------------- Quotes / Proposals ----------------
class QuoteItemIn(BaseModel):
    name: str
    description: str = ""
    qty: float = 1
    unit_price: float = 0


class QuoteCreate(BaseModel):
    lead_id: Optional[int] = None
    kind: str = "quote"  # quote | proposal
    title: str = ""
    items: list[QuoteItemIn]
    tax_rate: Optional[float] = None
    notes: Optional[str] = ""


class QuoteDraftRequest(BaseModel):
    brief: str


class QuoteStatusUpdate(BaseModel):
    status: str  # draft, sent, accepted, declined, expired


class QuoteOut(ORMBase):
    id: int
    lead_id: Optional[int] = None
    kind: str
    title: str
    items: list[dict]
    subtotal: float
    tax_rate: float
    total: float
    status: str
    notes: str
    valid_until: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    created_at: datetime


# ---------------- Expenses / Revenue ----------------
class ExpenseCreate(BaseModel):
    category: str = "general"
    description: str = ""
    amount: float
    date: Optional[datetime] = None
    recurring: bool = False


class ExpenseOut(ORMBase):
    id: int
    category: str
    description: str
    amount: float
    date: datetime
    recurring: bool


class RevenueCreate(BaseModel):
    lead_id: Optional[int] = None
    description: str = ""
    amount: float
    date: Optional[datetime] = None


class RevenueOut(ORMBase):
    id: int
    lead_id: Optional[int] = None
    description: str
    amount: float
    date: datetime


# ---------------- Email ----------------
class EmailSendRequest(BaseModel):
    lead_id: Optional[int] = None
    to_email: Optional[str] = None
    subject: str
    template: str
    context: Optional[dict[str, Any]] = None


# ---------------- Service catalog ----------------
class ServiceCatalogCreate(BaseModel):
    name: str
    description: str = ""
    unit_price: float = 0
    unit: str = "flat"
    active: bool = True


class ServiceCatalogOut(ORMBase):
    id: int
    name: str
    description: str
    unit_price: float
    unit: str
    active: bool
