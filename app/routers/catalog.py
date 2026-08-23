from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import require_dashboard_key

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("", response_model=list[schemas.ServiceCatalogOut])
def list_catalog(db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    return db.query(models.ServiceCatalogItem).order_by(models.ServiceCatalogItem.name).all()


@router.post("", response_model=schemas.ServiceCatalogOut)
def create_catalog_item(
    payload: schemas.ServiceCatalogCreate,
    db: Session = Depends(get_db),
    _=Depends(require_dashboard_key),
):
    item = models.ServiceCatalogItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{item_id}")
def delete_catalog_item(item_id: int, db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    item = db.get(models.ServiceCatalogItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="catalog item not found")
    db.delete(item)
    db.commit()
    return {"ok": True}
