"""
Reads form submissions from Netlify Forms so new website leads show up in
the dashboard and can be synced into the Leads pipeline.

Extra env vars needed:
  NETLIFY_TOKEN    = a Netlify Personal Access Token
                     (Netlify -> User settings -> Applications ->
                      Personal access tokens -> New access token)
  NETLIFY_SITE_ID  = your site's API ID
                     (Netlify -> Site configuration -> Site details)
  INTAKE_FORM_NAME = "perez-intake" (default; matches the form)
"""

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import config, models
from ..database import get_db
from ..security import require_dashboard_key

router = APIRouter(tags=["intake"])


async def _fetch_submissions() -> list[dict]:
    if not config.NETLIFY_TOKEN or not config.NETLIFY_SITE_ID:
        raise HTTPException(status_code=500, detail="NETLIFY_TOKEN / NETLIFY_SITE_ID not set on server")

    url = f"https://api.netlify.com/api/v1/sites/{config.NETLIFY_SITE_ID}/submissions"
    headers = {"Authorization": f"Bearer {config.NETLIFY_TOKEN}"}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get(url, headers=headers, params={"per_page": 100})
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"netlify request failed: {e}")

    if r.status_code != 200:
        raise HTTPException(status_code=r.status_code, detail=r.text[:300])

    out = []
    for s in r.json():
        name = s.get("form_name")
        if name and name != config.INTAKE_FORM_NAME:
            continue
        out.append(
            {
                "id": str(s.get("id")),
                "created_at": s.get("created_at"),
                "form_name": name,
                "data": s.get("data", {}),
            }
        )
    return out


@router.get("/intake")
async def intake(key: str = Query("", description="optional shared secret")):
    if config.DASHBOARD_API_KEY and key != config.DASHBOARD_API_KEY:
        raise HTTPException(status_code=401, detail="bad key")
    return await _fetch_submissions()


@router.post("/intake/sync")
async def intake_sync(db: Session = Depends(get_db), _=Depends(require_dashboard_key)):
    """Pulls Netlify submissions and creates a Lead for any one not already imported
    (matched by email, then phone). Safe to call repeatedly, e.g. from a cron job."""
    submissions = await _fetch_submissions()
    created = 0
    for sub in submissions:
        data = sub.get("data", {})
        email = data.get("email") or data.get("Email")
        phone = data.get("phone") or data.get("Phone")
        if not email and not phone:
            continue

        existing = None
        if email:
            existing = db.query(models.Lead).filter(models.Lead.email == email).first()
        if existing is None and phone:
            existing = db.query(models.Lead).filter(models.Lead.phone == phone).first()
        if existing is not None:
            continue

        db.add(
            models.Lead(
                name=data.get("name") or data.get("Name") or "",
                email=email,
                phone=phone,
                company=data.get("company") or data.get("Company"),
                source="netlify",
                notes=data.get("message") or data.get("Message") or "",
            )
        )
        created += 1

    db.commit()
    return {"checked": len(submissions), "created": created}
