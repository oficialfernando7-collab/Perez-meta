"""
Perez Digital — Meta Ads backend proxy
--------------------------------------
A tiny FastAPI service that sits between your dashboard and the Meta
Marketing API. It keeps your access token on the server (never in the
dashboard file) and returns clean numbers the dashboard understands.

The dashboard calls:  GET  {YOUR_BACKEND_URL}/insights?account_id=123456789
This returns:         {"spend":..., "impressions":..., "clicks":...,
                       "leads":..., "revenue":..., "booked":...}

------------------------------------------------------------------
SETUP (one time)
------------------------------------------------------------------
1. Create a Meta app at developers.facebook.com  ->  add the
   "Marketing API" product.
2. Generate a long-lived System User access token with the
   ads_read permission, from Business Settings -> System Users.
3. Find each client's Ad Account ID (the number after 'act_' in
   Ads Manager). Put that number in the dashboard under
   "Edit data" -> Meta Ad Account ID.
4. Install + run:
       pip install fastapi "uvicorn[standard]" httpx
       export META_ACCESS_TOKEN="your_long_lived_token"
       uvicorn meta_proxy:app --host 0.0.0.0 --port 8000
5. Deploy it somewhere with HTTPS (Render, Railway, Fly.io, a VPS,
   etc.), then paste that public URL into the dashboard's
   "Meta sync" box.

Security notes:
 - Lock CORS_ORIGINS to your dashboard's domain in production.
 - Add an API key check (see OPTIONAL_API_KEY) so only your
   dashboard can call it.
"""

import os
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

GRAPH_VERSION = "v21.0"  # bump to the current Graph API version when needed
ACCESS_TOKEN = os.environ.get("META_ACCESS_TOKEN", "")
DATE_PRESET = os.environ.get("META_DATE_PRESET", "last_30d")

# In production set this to your dashboard's exact origin, e.g.
# ["https://dashboard.perezdigital.co"]
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")

# OPTIONAL: require a shared secret so only your dashboard can call this.
# Set DASHBOARD_API_KEY and send it as ?key=... from the dashboard.
OPTIONAL_API_KEY = os.environ.get("DASHBOARD_API_KEY", "")

app = FastAPI(title="Perez Digital Meta Proxy")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET"],
    allow_headers=["*"],
)

# Which Meta "action_type" values count as a lead / a booked job / revenue.
LEAD_ACTIONS = {
    "lead",
    "onsite_conversion.lead_grouped",
    "offsite_conversion.fb_pixel_lead",
    "leadgen.other",
}
PURCHASE_ACTIONS = {
    "purchase",
    "offsite_conversion.fb_pixel_purchase",
    "onsite_conversion.purchase",
}


def _sum_actions(actions, wanted):
    total = 0.0
    for a in actions or []:
        if a.get("action_type") in wanted:
            try:
                total += float(a.get("value", 0))
            except (TypeError, ValueError):
                pass
    return total


@app.get("/")
def health():
    return {"ok": True, "service": "perez-digital-meta-proxy"}


@app.get("/insights")
async def insights(
    account_id: str = Query(..., description="Meta ad account id, with or without 'act_'"),
    key: str = Query("", description="optional shared secret"),
):
    if OPTIONAL_API_KEY and key != OPTIONAL_API_KEY:
        raise HTTPException(status_code=401, detail="bad key")
    if not ACCESS_TOKEN:
        raise HTTPException(status_code=500, detail="META_ACCESS_TOKEN not set on server")

    acct = account_id if account_id.startswith("act_") else f"act_{account_id}"
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{acct}/insights"
    params = {
        "fields": "spend,impressions,clicks,actions,action_values",
        "date_preset": DATE_PRESET,
        "access_token": ACCESS_TOKEN,
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get(url, params=params)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"meta request failed: {e}")

    if r.status_code != 200:
        # surface Meta's own error message to help debugging
        raise HTTPException(status_code=r.status_code, detail=r.text[:300])

    data = (r.json().get("data") or [{}])[0]
    actions = data.get("actions", [])
    action_values = data.get("action_values", [])

    leads = _sum_actions(actions, LEAD_ACTIONS)
    booked = _sum_actions(actions, PURCHASE_ACTIONS)
    revenue = _sum_actions(action_values, PURCHASE_ACTIONS)

    return {
        "account_id": acct,
        "spend": float(data.get("spend", 0) or 0),
        "impressions": int(float(data.get("impressions", 0) or 0)),
        "clicks": int(float(data.get("clicks", 0) or 0)),
        "leads": int(leads),
        "booked": int(booked),
        "revenue": float(revenue),
        "date_preset": DATE_PRESET,
    }


# ============================================================
# INTAKE LEADS — reads form submissions from Netlify Forms
# so they can show inside the Perez Digital dashboard.
#
# Extra env vars needed for this feature (in addition to META_*):
#   NETLIFY_TOKEN    = a Netlify Personal Access Token
#                      (Netlify -> User settings -> Applications ->
#                       Personal access tokens -> New access token)
#   NETLIFY_SITE_ID  = your site's API ID
#                      (Netlify -> Site configuration -> Site details)
#   INTAKE_FORM_NAME = "perez-intake" (default; matches the form)
# The dashboard calls GET {YOUR_BACKEND_URL}/intake
# ============================================================
NETLIFY_TOKEN = os.environ.get("NETLIFY_TOKEN", "")
NETLIFY_SITE_ID = os.environ.get("NETLIFY_SITE_ID", "")
INTAKE_FORM_NAME = os.environ.get("INTAKE_FORM_NAME", "perez-intake")


@app.get("/intake")
async def intake(key: str = Query("", description="optional shared secret")):
    if OPTIONAL_API_KEY and key != OPTIONAL_API_KEY:
        raise HTTPException(status_code=401, detail="bad key")
    if not NETLIFY_TOKEN or not NETLIFY_SITE_ID:
        raise HTTPException(
            status_code=500,
            detail="NETLIFY_TOKEN / NETLIFY_SITE_ID not set on server",
        )

    url = f"https://api.netlify.com/api/v1/sites/{NETLIFY_SITE_ID}/submissions"
    headers = {"Authorization": f"Bearer {NETLIFY_TOKEN}"}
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
        if name and name != INTAKE_FORM_NAME:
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
