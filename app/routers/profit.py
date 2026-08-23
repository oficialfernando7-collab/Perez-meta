from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..security import require_dashboard_key

router = APIRouter(prefix="/profit", tags=["profit"])


@router.get("/summary")
def profit_summary(
    start: Optional[datetime] = Query(None),
    end: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    rev_q = db.query(func.coalesce(func.sum(models.RevenueEntry.amount), 0.0))
    exp_q = db.query(func.coalesce(func.sum(models.Expense.amount), 0.0))
    if start:
        rev_q = rev_q.filter(models.RevenueEntry.date >= start)
        exp_q = exp_q.filter(models.Expense.date >= start)
    if end:
        rev_q = rev_q.filter(models.RevenueEntry.date <= end)
        exp_q = exp_q.filter(models.Expense.date <= end)

    revenue = rev_q.scalar() or 0.0
    expenses = exp_q.scalar() or 0.0
    profit = revenue - expenses
    margin = (profit / revenue * 100) if revenue else 0.0

    by_category = dict(
        db.query(models.Expense.category, func.coalesce(func.sum(models.Expense.amount), 0.0))
        .group_by(models.Expense.category)
        .all()
    )

    won_leads = db.query(func.count(models.Lead.id)).filter(models.Lead.status == "won").scalar() or 0
    quotes_sent = (
        db.query(func.count(models.Quote.id)).filter(models.Quote.status.in_(("sent", "accepted"))).scalar() or 0
    )
    quotes_accepted = db.query(func.count(models.Quote.id)).filter(models.Quote.status == "accepted").scalar() or 0
    win_rate = (quotes_accepted / quotes_sent * 100) if quotes_sent else 0.0

    return {
        "revenue": round(revenue, 2),
        "expenses": round(expenses, 2),
        "profit": round(profit, 2),
        "margin_pct": round(margin, 2),
        "expenses_by_category": {k: round(v, 2) for k, v in by_category.items()},
        "won_leads": won_leads,
        "quotes_sent": quotes_sent,
        "quotes_accepted": quotes_accepted,
        "quote_win_rate_pct": round(win_rate, 2),
    }
