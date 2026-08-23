from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import require_dashboard_key
from ..services import email_service

router = APIRouter(prefix="/email", tags=["email"])


@router.post("/send")
def send_manual(
    payload: schemas.EmailSendRequest,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    lead = db.get(models.Lead, payload.lead_id) if payload.lead_id else None
    to_email = payload.to_email or (lead.email if lead else None)
    if not to_email:
        raise HTTPException(status_code=422, detail="no recipient email")

    html = email_service.render_template(payload.template, lead=lead, **(payload.context or {}))
    email_service.send_email(to_email, payload.subject, html)
    db.add(
        models.EmailLog(
            lead_id=lead.id if lead else None,
            to_email=to_email,
            subject=payload.subject,
            template=payload.template,
            status="sent",
        )
    )
    db.commit()
    return {"ok": True}


@router.post("/run-followups")
def run_followups(db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    """Sends any due, not-yet-sent follow-up emails. Call this on a schedule
    (e.g. hourly) via the bundled GitHub Actions workflow or any external cron."""
    due = (
        db.query(models.FollowUp)
        .filter(models.FollowUp.sent.is_(False), models.FollowUp.scheduled_at <= datetime.utcnow())
        .all()
    )

    sent, skipped, failed = 0, 0, 0
    for fu in due:
        lead = db.get(models.Lead, fu.lead_id)
        if not lead or not lead.email or lead.status in ("won", "lost"):
            fu.sent = True
            skipped += 1
            continue
        try:
            html = email_service.render_template("follow_up.html", lead=lead, label=fu.label)
            email_service.send_email(lead.email, f"Following up, {lead.name or 'there'}", html)
            db.add(
                models.EmailLog(
                    lead_id=lead.id,
                    to_email=lead.email,
                    subject="Follow up",
                    template="follow_up.html",
                    status="sent",
                )
            )
            fu.sent = True
            sent += 1
        except Exception as e:
            db.add(
                models.EmailLog(
                    lead_id=lead.id,
                    to_email=lead.email,
                    subject="Follow up",
                    template="follow_up.html",
                    status="failed",
                    error=str(e),
                )
            )
            failed += 1

    db.commit()
    return {"checked": len(due), "sent": sent, "skipped": skipped, "failed": failed}
