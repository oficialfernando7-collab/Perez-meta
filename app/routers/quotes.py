from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from .. import config, models, schemas
from ..database import get_db
from ..security import require_dashboard_key
from ..services import ai_service, email_service, pdf_service

router = APIRouter(prefix="/quotes", tags=["quotes"])


def _compute_totals(items: list[dict], tax_rate: float) -> tuple[float, float]:
    subtotal = sum(float(i.get("qty", 1)) * float(i.get("unit_price", 0)) for i in items)
    total = subtotal * (1 + tax_rate / 100)
    return round(subtotal, 2), round(total, 2)


@router.post("", response_model=schemas.QuoteOut)
def create_quote(
    payload: schemas.QuoteCreate,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    items = [i.model_dump() for i in payload.items]
    tax_rate = payload.tax_rate if payload.tax_rate is not None else config.QUOTE_TAX_RATE
    subtotal, total = _compute_totals(items, tax_rate)

    quote = models.Quote(
        lead_id=payload.lead_id,
        kind=payload.kind,
        title=payload.title,
        items=items,
        subtotal=subtotal,
        tax_rate=tax_rate,
        total=total,
        notes=payload.notes or "",
        valid_until=datetime.utcnow() + timedelta(days=config.QUOTE_VALID_DAYS),
    )
    db.add(quote)
    db.commit()
    db.refresh(quote)
    return quote


@router.post("/draft-ai", response_model=list[schemas.QuoteItemIn])
def draft_ai(payload: schemas.QuoteDraftRequest, _=Depends(require_dashboard_key)):
    """Given a plain-English brief, asks Claude to draft quote line items you can
    review/edit before creating the quote. Requires ANTHROPIC_API_KEY."""
    items = ai_service.draft_quote_items(payload.brief)
    if not items:
        raise HTTPException(
            status_code=422,
            detail="AI drafting unavailable (set ANTHROPIC_API_KEY on the server) or the brief produced no items",
        )
    return items


@router.get("", response_model=list[schemas.QuoteOut])
def list_quotes(db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    return db.query(models.Quote).order_by(models.Quote.created_at.desc()).all()


@router.get("/{quote_id}", response_model=schemas.QuoteOut)
def get_quote(quote_id: int, db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    quote = db.get(models.Quote, quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="quote not found")
    return quote


@router.get("/{quote_id}/pdf")
def get_quote_pdf(quote_id: int, db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    quote = db.get(models.Quote, quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="quote not found")
    lead = db.get(models.Lead, quote.lead_id) if quote.lead_id else None
    pdf_bytes = pdf_service.build_quote_pdf(quote, lead)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{quote.kind}-{quote.id}.pdf"'},
    )


@router.post("/{quote_id}/send", response_model=schemas.QuoteOut)
def send_quote(quote_id: int, db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    quote = db.get(models.Quote, quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="quote not found")
    lead = db.get(models.Lead, quote.lead_id) if quote.lead_id else None
    if not lead or not lead.email:
        raise HTTPException(status_code=422, detail="quote has no linked lead with an email address")

    pdf_bytes = pdf_service.build_quote_pdf(quote, lead)
    template = "proposal_delivery.html" if quote.kind == "proposal" else "quote_delivery.html"
    html = email_service.render_template(template, lead=lead, quote=quote)
    subject = f"Your {quote.kind} from {config.COMPANY_NAME} — {quote.title or ''}".strip()

    try:
        email_service.send_email(
            lead.email,
            subject,
            html,
            attachments=[
                {
                    "content": pdf_bytes,
                    "maintype": "application",
                    "subtype": "pdf",
                    "filename": f"{quote.kind}-{quote.id}.pdf",
                }
            ],
        )
        db.add(
            models.EmailLog(
                lead_id=lead.id, to_email=lead.email, subject=subject, template=template, status="sent"
            )
        )
        quote.status = "sent"
        quote.sent_at = datetime.utcnow()
        lead.status = "quoted"
    except Exception as e:
        db.add(
            models.EmailLog(
                lead_id=lead.id,
                to_email=lead.email,
                subject=subject,
                template=template,
                status="failed",
                error=str(e),
            )
        )
        db.commit()
        raise HTTPException(status_code=502, detail=f"failed to send email: {e}")

    db.commit()
    db.refresh(quote)
    return quote


@router.patch("/{quote_id}/status", response_model=schemas.QuoteOut)
def update_status(
    quote_id: int,
    payload: schemas.QuoteStatusUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    quote = db.get(models.Quote, quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="quote not found")

    quote.status = payload.status

    if payload.status == "accepted":
        db.add(
            models.RevenueEntry(
                lead_id=quote.lead_id,
                quote_id=quote.id,
                description=f"{quote.kind} #{quote.id} accepted",
                amount=quote.total,
            )
        )
        lead = db.get(models.Lead, quote.lead_id) if quote.lead_id else None
        if lead:
            lead.status = "won"
            if lead.email:
                try:
                    html = email_service.render_template("thank_you.html", lead=lead, quote=quote)
                    email_service.send_email(lead.email, f"Thank you, {lead.name or 'there'}!", html)
                    db.add(
                        models.EmailLog(
                            lead_id=lead.id,
                            to_email=lead.email,
                            subject="Thank you",
                            template="thank_you.html",
                            status="sent",
                        )
                    )
                except Exception as e:
                    db.add(
                        models.EmailLog(
                            lead_id=lead.id,
                            to_email=lead.email,
                            subject="Thank you",
                            template="thank_you.html",
                            status="failed",
                            error=str(e),
                        )
                    )

    db.commit()
    db.refresh(quote)
    return quote
