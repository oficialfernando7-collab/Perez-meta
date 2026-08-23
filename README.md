# Perez Digital — AI Agency Backend

A FastAPI backend that runs the operational side of the agency:

- **Leads** — a simple pipeline (new → contacted → hot → quoted → won/lost)
- **Calls** — an intake endpoint for AI voice-calling platforms (Bland.ai, Vapi,
  Retell, Synthflow, Twilio+AI, etc), with Claude-powered call summaries,
  sentiment, and outcome tagging
- **Quotes & proposals** — build line-item quotes (optionally AI-drafted from a
  plain-English brief), generate a branded PDF, and email it to the lead
- **Email automation** — an automatic welcome email on new leads, a scheduled
  follow-up sequence, and delivery emails for quotes/proposals/thank-yous
- **Profit tracking** — log expenses and revenue, get a profit/margin summary
  and quote win-rate

Nothing here requires the AI or email pieces to be configured — the app runs
and stores data either way, it just sends fewer emails / falls back to
keyword-based call summaries without an SMTP or Anthropic key.

## 1. Setup

```
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Visit `http://localhost:8000/docs` for interactive API docs (Swagger UI) —
the fastest way to try every endpoint by hand.

## 2. Environment variables

None are required to start the app locally. Set the ones relevant to you:

| Variable | Purpose |
|---|---|
| `DASHBOARD_API_KEY` | Shared secret your dashboard sends as `?key=...` or an `X-Api-Key` header. Leave unset while testing. |
| `CALLS_WEBHOOK_SECRET` | Separate secret for `/calls/webhook`, since your AI calling platform (not your dashboard) calls that one. |
| `DATABASE_URL` | Defaults to a local SQLite file (`sqlite:///./agency.db`). Set to a Postgres URL for anything you need to persist on a host with an ephemeral filesystem (see Render note below). |
| `ANTHROPIC_API_KEY` / `ANTHROPIC_MODEL` | Powers call-transcript summarization and AI-drafted quote line items. Optional — both fall back to simple heuristics without it. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM`, `EMAIL_FROM_NAME` | Outbound email. Any standard SMTP provider works (Gmail app password, SendGrid, Postmark, etc). |
| `COMPANY_NAME`, `COMPANY_EMAIL`, `COMPANY_PHONE`, `COMPANY_WEBSITE` | Shown on quote/proposal PDFs and in emails. |
| `QUOTE_TAX_RATE`, `QUOTE_VALID_DAYS` | Defaults applied to new quotes. |
| `AUTO_WELCOME_EMAIL` | `true`/`false` — send a welcome email the moment a lead is created. Default `true`. |
| `FOLLOW_UP_DAYS` | Comma-separated day offsets for the automatic follow-up sequence. Default `1,3,7`. |
| `NETLIFY_TOKEN`, `NETLIFY_SITE_ID`, `INTAKE_FORM_NAME` | Only needed if you're pulling leads from a Netlify-hosted contact form. |
| `CORS_ORIGINS` | Comma-separated list of origins allowed to call this API. Defaults to `*`; lock this down to your dashboard's domain in production. |

## 3. Deploying (Render)

`render.yaml` is a Render Blueprint. In Render: **New → Blueprint**, point it
at this repo, and it will provision the service and prompt you for each
secret. The start command is `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

**Database persistence:** Render's free plan wipes the filesystem on every
deploy/restart, so the default SQLite file won't survive. Create a free
Render Postgres instance and set `DATABASE_URL` to its connection string
(add `psycopg2-binary` to `requirements.txt` first).

## 4. Connecting an AI calling platform

Point your provider's post-call webhook at:

```
POST {BACKEND_URL}/calls/webhook?secret=CALLS_WEBHOOK_SECRET
```

with a JSON body like:

```json
{
  "provider": "bland",
  "phone_number": "+15551234567",
  "contact_name": "Jane Smith",
  "transcript": "...",
  "duration_seconds": 143,
  "recording_url": "https://..."
}
```

If `summary` / `sentiment` / `outcome` aren't included, Claude derives them
from the transcript (or a keyword heuristic runs instead, if no
`ANTHROPIC_API_KEY` is set). A lead is matched by phone number or created if
none exists. An `outcome` of `interested` or `booked` automatically marks the
lead "hot". Most providers let you customize the webhook payload shape — map
their fields to the ones above, or ask to extend `app/routers/calls.py` with
a small adapter for your specific provider.

## 5. The follow-up email cron

New leads get a follow-up sequence scheduled automatically (`FOLLOW_UP_DAYS`).
`POST /email/run-followups` sends whatever's due. Nothing calls this on its
own — a bundled GitHub Actions workflow (`.github/workflows/run-followups.yml`)
hits it every hour. To enable it, add two repo secrets under
**Settings → Secrets and variables → Actions**:

- `BACKEND_URL` — your deployed backend's base URL
- `DASHBOARD_API_KEY` — same value as the env var on the backend

## 6. Endpoint overview

| Area | Endpoints |
|---|---|
| Leads | `GET/POST /leads`, `GET /leads/{id}`, `PATCH /leads/{id}` |
| Calls | `POST /calls/webhook`, `POST /calls` (manual), `GET /calls`, `POST /calls/{id}/resummarize` |
| Quotes/Proposals | `GET/POST /quotes`, `POST /quotes/draft-ai`, `GET /quotes/{id}`, `GET /quotes/{id}/pdf`, `POST /quotes/{id}/send`, `PATCH /quotes/{id}/status` |
| Service catalog | `GET/POST /catalog`, `DELETE /catalog/{id}` |
| Expenses | `GET/POST /expenses` |
| Revenue | `GET/POST /revenue` |
| Profit | `GET /profit/summary?start=&end=` |
| Email | `POST /email/send`, `POST /email/run-followups` |
| Lead intake | `GET /intake`, `POST /intake/sync` |

All dashboard-facing endpoints accept the key as `?key=...` or an `X-Api-Key`
header. Set `quote.kind` to `"proposal"` instead of `"quote"` to use the
proposal PDF layout and email copy.

## 7. The dashboard

`dashboard/` is a static, dependency-free HTML/CSS/JS app (no build step)
that drives everything above: Overview (profit/margin/win-rate), Leads,
Calls (with transcript/summary viewer), Quotes & Proposals (line-item
builder, AI-draft, PDF, send, accept), and Money (expenses, revenue,
service catalog, a manual "run follow-ups now" button).

**Run it locally:**

```
cd dashboard
python3 -m http.server 8080
```

Open `http://localhost:8080`, go to **Settings**, and enter your backend's
URL and `DASHBOARD_API_KEY`. Both are stored only in that browser's
`localStorage` — nothing is hardcoded, so the same static files work
against local, staging, or production backends.

**Deploy it:** `netlify.toml` at the repo root publishes `dashboard/` as a
static site — connect this repo to Netlify and it deploys automatically,
independent of the backend (which deploys via `render.yaml`/Render, or
anywhere else that runs the `app/` package). Any static host works equally
well (GitHub Pages, Vercel, S3, etc) since it's just static files.

Since the API key lives in the browser and is sent with every request, treat
it like any client-side secret — fine for a small internal team, but set
`CORS_ORIGINS` on the backend to your dashboard's real domain before
sharing the key beyond people you trust with write access.
