import datetime as dt

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    Float,
)
from sqlalchemy.orm import relationship

from .database import Base


def now() -> dt.datetime:
    return dt.datetime.utcnow()


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, default="")
    email = Column(String, nullable=True, index=True)
    phone = Column(String, nullable=True, index=True)
    company = Column(String, nullable=True)
    source = Column(String, default="manual")  # manual, netlify, call, api
    status = Column(String, default="new")  # new, contacted, hot, quoted, won, lost
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=now)

    calls = relationship("Call", back_populates="lead")
    quotes = relationship("Quote", back_populates="lead")
    follow_ups = relationship("FollowUp", back_populates="lead")


class Call(Base):
    __tablename__ = "calls"

    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    provider = Column(String, default="")  # bland, vapi, retell, synthflow, twilio, manual...
    external_call_id = Column(String, nullable=True)
    phone_number = Column(String, nullable=True)
    direction = Column(String, default="outbound")  # inbound, outbound
    duration_seconds = Column(Integer, default=0)
    transcript = Column(Text, default="")
    summary = Column(Text, default="")
    sentiment = Column(String, default="")  # positive, neutral, negative
    outcome = Column(String, default="")  # interested, not_interested, callback, voicemail, booked
    recording_url = Column(String, default="")
    raw_payload = Column(JSON, default=dict)
    created_at = Column(DateTime, default=now)

    lead = relationship("Lead", back_populates="calls")


class ServiceCatalogItem(Base):
    """Reusable priced services/packages your agency sells, so quotes can be built fast."""

    __tablename__ = "service_catalog"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text, default="")
    unit_price = Column(Float, default=0.0)
    unit = Column(String, default="flat")  # flat, hour, month
    active = Column(Boolean, default=True)


class Quote(Base):
    __tablename__ = "quotes"

    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    kind = Column(String, default="quote")  # quote, proposal
    title = Column(String, default="")
    items = Column(JSON, default=list)  # [{"name","description","qty","unit_price"}]
    subtotal = Column(Float, default=0.0)
    tax_rate = Column(Float, default=0.0)
    total = Column(Float, default=0.0)
    status = Column(String, default="draft")  # draft, sent, accepted, declined, expired
    notes = Column(Text, default="")
    valid_until = Column(DateTime, nullable=True)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=now)

    lead = relationship("Lead", back_populates="quotes")


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True)
    category = Column(String, default="general")
    description = Column(String, default="")
    amount = Column(Float, default=0.0)
    date = Column(DateTime, default=now)
    recurring = Column(Boolean, default=False)


class RevenueEntry(Base):
    __tablename__ = "revenue_entries"

    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    quote_id = Column(Integer, ForeignKey("quotes.id"), nullable=True)
    description = Column(String, default="")
    amount = Column(Float, default=0.0)
    date = Column(DateTime, default=now)


class EmailLog(Base):
    __tablename__ = "email_log"

    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    to_email = Column(String, default="")
    subject = Column(String, default="")
    template = Column(String, default="")
    status = Column(String, default="sent")  # sent, failed
    error = Column(Text, default="")
    sent_at = Column(DateTime, default=now)


class FollowUp(Base):
    __tablename__ = "follow_ups"

    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.id"))
    label = Column(String, default="")  # e.g. "day_3"
    scheduled_at = Column(DateTime)
    sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=now)

    lead = relationship("Lead", back_populates="follow_ups")
