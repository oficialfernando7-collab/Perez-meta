"""
Call intake for AI voice-calling platforms (Bland.ai, Vapi, Retell, Synthflow,
Twilio + an AI layer, etc). Point your provider's post-call / webhook setting at:

    POST {BACKEND_URL}/calls/webhook?secret=CALLS_WEBHOOK_SECRET

with a JSON body roughly matching CallWebhookIn (see schemas.py) — most
providers let you customize the webhook payload shape or map fields, so adjust
field names on their side (or add a tiny adapter here) to match: phone_number,
transcript, summary, sentiment, outcome, duration_seconds, recording_url.

If summary/sentiment/outcome aren't provided, we ask Claude to derive them
from the transcript (or fall back to a keyword heuristic if no AI key is set).
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import require_dashboard_key, require_webhook_secret
from ..services import ai_service

router = APIRouter(prefix="/calls", tags=["calls"])


def _find_or_create_lead(db: Session, payload: schemas.CallWebhookIn) -> models.Lead | None:
    lead = None
    if payload.lead_id:
        lead = db.get(models.Lead, payload.lead_id)
    if lead is None and payload.phone_number:
        lead = db.query(models.Lead).filter(models.Lead.phone == payload.phone_number).first()
    if lead is None and (payload.phone_number or payload.contact_name):
        lead = models.Lead(name=payload.contact_name or "", phone=payload.phone_number, source="call")
        db.add(lead)
        db.commit()
        db.refresh(lead)
    return lead


def _ingest_call(db: Session, payload: schemas.CallWebhookIn) -> models.Call:
    lead = _find_or_create_lead(db, payload)

    summary, sentiment, outcome = payload.summary, payload.sentiment, payload.outcome
    if not summary and payload.transcript:
        ai = ai_service.summarize_call(payload.transcript)
        summary = summary or ai["summary"]
        sentiment = sentiment or ai["sentiment"]
        outcome = outcome or ai["outcome"]

    call = models.Call(
        lead_id=lead.id if lead else None,
        provider=payload.provider or "",
        external_call_id=payload.external_call_id,
        phone_number=payload.phone_number,
        direction=payload.direction or "outbound",
        duration_seconds=payload.duration_seconds or 0,
        transcript=payload.transcript or "",
        summary=summary or "",
        sentiment=sentiment or "",
        outcome=outcome or "",
        recording_url=payload.recording_url or "",
        raw_payload=payload.raw or {},
    )
    db.add(call)

    if lead and outcome in ("interested", "booked"):
        lead.status = "hot"

    db.commit()
    db.refresh(call)
    return call


@router.post("/webhook", response_model=schemas.CallOut)
def calls_webhook(
    payload: schemas.CallWebhookIn,
    db: Session = Depends(get_db),
    _=Depends(require_webhook_secret),
):
    return _ingest_call(db, payload)


@router.post("", response_model=schemas.CallOut)
def log_call_manually(
    payload: schemas.CallWebhookIn,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    """Dashboard-authenticated way to log a call that didn't come through the webhook."""
    return _ingest_call(db, payload)


@router.get("", response_model=list[schemas.CallOut])
def list_calls(db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    return db.query(models.Call).order_by(models.Call.created_at.desc()).all()


@router.post("/{call_id}/resummarize", response_model=schemas.CallOut)
def resummarize(call_id: int, db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    call = db.get(models.Call, call_id)
    if not call:
        raise HTTPException(status_code=404, detail="call not found")
    ai = ai_service.summarize_call(call.transcript)
    call.summary, call.sentiment, call.outcome = ai["summary"], ai["sentiment"], ai["outcome"]
    db.commit()
    db.refresh(call)
    return call
