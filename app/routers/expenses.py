from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import require_dashboard_key

router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.get("", response_model=list[schemas.ExpenseOut])
def list_expenses(db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    return db.query(models.Expense).order_by(models.Expense.date.desc()).all()


@router.post("", response_model=schemas.ExpenseOut)
def create_expense(
    payload: schemas.ExpenseCreate,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    data = payload.model_dump()
    data["date"] = data["date"] or datetime.utcnow()
    expense = models.Expense(**data)
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense
