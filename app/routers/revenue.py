from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import require_dashboard_key

router = APIRouter(prefix="/revenue", tags=["revenue"])


@router.get("", response_model=list[schemas.RevenueOut])
def list_revenue(db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    return db.query(models.RevenueEntry).order_by(models.RevenueEntry.date.desc()).all()


@router.post("", response_model=schemas.RevenueOut)
def create_revenue(
    payload: schemas.RevenueCreate,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    data = payload.model_dump()
    data["date"] = data["date"] or datetime.utcnow()
    entry = models.RevenueEntry(**data)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
