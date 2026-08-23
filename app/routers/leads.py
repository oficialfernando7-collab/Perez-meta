from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import config, models, schemas
from ..database import get_db
from ..security import require_dashboard_key
from ..services import email_service

router = APIRouter(prefix="/leads", tags=["leads"])


def _schedule_follow_ups(db: Session, lead: models.Lead) -> None:
    for day in config.FOLLOW_UP_DAYS:
        db.add(
            models.FollowUp(
                lead_id=lead.id,
                label=f"day_{day}",
                scheduled_at=datetime.utcnow() + timedelta(days=day),
            )
        )
    db.commit()


@router.get("", response_model=list[schemas.LeadOut])
def list_leads(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    q = db.query(models.Lead)
    if status:
        q = q.filter(models.Lead.status == status)
    return q.order_by(models.Lead.created_at.desc()).all()


@router.post("", response_model=schemas.LeadOut)
def create_lead(
    payload: schemas.LeadCreate,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    lead = models.Lead(**payload.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)

    _schedule_follow_ups(db, lead)

    if config.AUTO_WELCOME_EMAIL and lead.email:
        try:
            html = email_service.render_template("welcome.html", lead=lead)
            email_service.send_email(lead.email, f"Thanks for reaching out, {lead.name or 'there'}!", html)
            db.add(
                models.EmailLog(
                    lead_id=lead.id, to_email=lead.email, subject="Welcome", template="welcome.html", status="sent"
                )
            )
        except Exception as e:  # SMTP not configured, bad address, etc.
            db.add(
                models.EmailLog(
                    lead_id=lead.id,
                    to_email=lead.email,
                    subject="Welcome",
                    template="welcome.html",
                    status="failed",
                    error=str(e),
                )
            )
        db.commit()

    return lead


@router.get("/{lead_id}", response_model=schemas.LeadOut)
def get_lead(lead_id: int, db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    lead = db.get(models.Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="lead not found")
    return lead


@router.patch("/{lead_id}", response_model=schemas.LeadOut)
def update_lead(
    lead_id: int,
    payload: schemas.LeadUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    lead = db.get(models.Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="lead not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(lead, k, v)
    db.commit()
    db.refresh(lead)
    return lead
