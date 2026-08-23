from fastapi import Header, Query, HTTPException

from . import config


def require_dashboard_key(key: str = Query(""), x_api_key: str = Header(default="")) -> bool:
    """Gate dashboard-facing endpoints behind DASHBOARD_API_KEY, if set.
    Accepts either ?key=... (handy for simple GET links) or an X-Api-Key header."""
    if config.DASHBOARD_API_KEY and key != config.DASHBOARD_API_KEY and x_api_key != config.DASHBOARD_API_KEY:
        raise HTTPException(status_code=401, detail="bad key")
    return True


def require_webhook_secret(secret: str = Query(""), x_webhook_secret: str = Header(default="")) -> bool:
    """Gate the AI-calling-platform webhook behind CALLS_WEBHOOK_SECRET, if set.
    Kept separate from DASHBOARD_API_KEY since a different, external party calls this one."""
    if (
        config.CALLS_WEBHOOK_SECRET
        and secret != config.CALLS_WEBHOOK_SECRET
        and x_webhook_secret != config.CALLS_WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=401, detail="bad webhook secret")
    return True
