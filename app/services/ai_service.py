"""
AI helpers powered by the Anthropic API (Claude). Both functions degrade to a
simple heuristic if ANTHROPIC_API_KEY isn't set, so the rest of the app works
without an AI key — you just get less-polished summaries and no AI-drafted
quote line items.
"""

import json

from .. import config


def _client():
    if not config.ANTHROPIC_API_KEY:
        return None
    import anthropic

    return anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)


def _text_of(resp) -> str:
    return "".join(block.text for block in resp.content if hasattr(block, "text"))


def summarize_call(transcript: str) -> dict:
    """Returns {"summary": str, "sentiment": positive|neutral|negative, "outcome": ...}."""
    client = _client()
    if client is None or not (transcript or "").strip():
        return _naive_summary(transcript or "")

    prompt = (
        "You analyze sales call transcripts for a marketing agency. Given the "
        "transcript below, respond with ONLY a JSON object with keys "
        "'summary' (2-3 sentences), 'sentiment' (positive|neutral|negative), and "
        "'outcome' (interested|not_interested|callback|voicemail|booked).\n\n"
        f"TRANSCRIPT:\n{transcript}"
    )
    resp = client.messages.create(
        model=config.ANTHROPIC_MODEL,
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    text = _text_of(resp)
    try:
        data = json.loads(text)
        return {
            "summary": data.get("summary", ""),
            "sentiment": data.get("sentiment", "neutral"),
            "outcome": data.get("outcome", ""),
        }
    except (ValueError, AttributeError):
        return {"summary": text[:500], "sentiment": "neutral", "outcome": ""}


def _naive_summary(transcript: str) -> dict:
    words = transcript.lower()
    if any(w in words for w in ("not interested", "no thanks", "remove me")):
        outcome, sentiment = "not_interested", "negative"
    elif any(w in words for w in ("interested", "sounds good", "let's do it", "sign me up")):
        outcome, sentiment = "interested", "positive"
    elif "voicemail" in words:
        outcome, sentiment = "voicemail", "neutral"
    else:
        outcome, sentiment = "callback", "neutral"
    snippet = transcript.strip().replace("\n", " ")[:280]
    return {"summary": snippet, "sentiment": sentiment, "outcome": outcome}


def draft_quote_items(brief: str) -> list:
    """Ask Claude to draft 2-5 quote line items from a plain-English brief.
    Returns [] if no AI key is configured or the brief is empty."""
    client = _client()
    if client is None or not (brief or "").strip():
        return []

    prompt = (
        "You are a pricing assistant for a digital marketing agency. Given the "
        "brief below, propose 2-5 line items for a client quote. Respond with "
        "ONLY a JSON array of objects with keys 'name', 'description', 'qty', "
        "'unit_price' (plain USD numbers, no currency symbols).\n\n"
        f"BRIEF:\n{brief}"
    )
    resp = client.messages.create(
        model=config.ANTHROPIC_MODEL,
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    text = _text_of(resp)
    try:
        items = json.loads(text)
        return items if isinstance(items, list) else []
    except ValueError:
        return []
