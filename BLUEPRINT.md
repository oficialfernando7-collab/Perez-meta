# AI Automation Agency — Business Blueprint

A productized playbook for running an agency that installs "AI employees" for
small and mid-size business owners: an inbox that answers itself, a phone
that never goes to voicemail, and a dashboard that shows profit per job in
real time. This builds directly on the Meta ads + lead-intake backend already
in this repo (`meta_proxy.py`, `render.yaml`) — that becomes the profit/job
tracking module described in Pillar 3.

---

## 1. Positioning

**One-line pitch:** "We give your business an AI front office — it answers
every call and email, books the job, and shows you exactly what you made on
it."

**Who this is for (ICP):** owner-operator and small-team businesses that live
or die on responsiveness and job-level margin, and that currently lose leads
to slow follow-up:

- Home services (HVAC, plumbing, electrical, roofing, landscaping, cleaning, pest control)
- Contractors / trades / remodelers
- Med-spas, dental, chiropractic, and other appointment-driven local services
- Auto repair / detailing shops
- Local marketing, real estate, and insurance agencies

**Why they buy:** every one of these owners has said some version of "I know
I'm losing leads because I can't answer the phone fast enough" or "I have no
idea what I actually made on that job after materials and ad spend." Those
two sentences are the whole sales pitch — the offers below are built to
answer them literally.

---

## 2. The Four Pillars (productized offer)

Package these as modules, not a menu of "AI stuff" — each module maps to a
number the owner already worries about.

### Pillar 1 — AI Email Automation
- Shared/support inbox triage: classify incoming email (lead, complaint,
  invoice question, scheduling, spam) and route or auto-draft.
- Auto-drafted replies to common questions (pricing, availability, service
  area) held for one-click approval, graduating to full autosend once
  trusted.
- Lead nurture sequences: instant reply to a new inquiry, 3–5 step follow-up
  drip for leads that go quiet, re-engagement for old estimates.
- Weekly digest email to the owner: leads in, jobs booked, follow-ups sent.

**Stack:** Gmail/Outlook API or a shared inbox (Front, Missive) → LLM
(Claude/OpenAI) for classification + drafting → orchestrator (n8n/Make) to
route and send.

### Pillar 2 — AI Call Automation
- AI voice receptionist: answers every call, 24/7, in the owner's voice/tone,
  qualifies the caller, and books directly into the calendar.
- Missed-call text-back: any call that isn't answered instantly gets a text
  within seconds ("Sorry we missed you — what can we help with?") — this
  single automation is usually the highest-ROI item in the whole stack.
- Call transcription + summary pushed to the CRM/job record automatically.
- After-hours emergency triage/routing for trades that offer 24/7 service.

**Stack:** Twilio (numbers/SMS) + an AI voice platform (Vapi, Retell AI,
Bland AI, or Air.ai-style) → calendar (GHL, Calendly, Google Calendar) →
CRM write-back.

### Pillar 3 — Profit & Job Tracking Dashboard
This is the module this repo already implements the backend for.
`meta_proxy.py` pulls Meta ad spend, leads, and revenue via the Graph API;
`/intake` pulls lead form submissions from Netlify. The blueprint extends
that pattern:

- **Ad spend → lead → job → revenue** funnel in one view, per campaign.
- **Job costing:** for each booked job, track quoted price, materials/labor
  cost, and resulting margin — not just "revenue," but profit per job.
- **Cost-per-lead / cost-per-booked-job** computed automatically from the ad
  spend already pulled in `insights()`.
- Owner-facing dashboard (the "Edit data" style front end this repo's proxy
  is designed to feed) showing: spend, leads, booked jobs, revenue, and
  margin — refreshed on a schedule, no manual spreadsheet.

**Stack (already started here):** FastAPI proxy on Render (`render.yaml`) +
Meta Marketing API + Netlify Forms → a lightweight dashboard front end →
optionally a real CRM/DB (Airtable, Postgres, or GHL's own reporting) once
volume outgrows the current in-memory pull model.

### Pillar 4 — Everything Else (upsell modules once trust is established)
- Review/reputation automation: auto-request a Google review after a job is
  marked complete; flag negative sentiment to the owner before it goes public.
- Invoicing follow-up: automatic payment reminders for unpaid invoices.
- Estimate follow-up: nudge sequence for quotes that haven't converted.
- Scheduling/dispatch optimization for multi-tech field service teams.

---

## 3. Packaging & Pricing (typical structure agencies in this space use)

| Tier | What's included | Setup fee | Monthly |
|---|---|---|---|
| **Starter — "Never Miss a Lead"** | Missed-call text-back, AI email auto-reply, basic lead-intake dashboard | $1,500–$3,000 | $300–$500 |
| **Growth — "Front Office"** | + AI voice receptionist w/ booking, full email nurture sequences, profit/job dashboard (Pillar 3) | $3,000–$6,000 | $700–$1,500 |
| **Scale — "Full Back Office"** | + review automation, invoicing follow-up, multi-location/multi-tech dispatch, monthly optimization call | $6,000–$12,000+ | $1,500–$3,000+ |

Notes on this model (consistent with how most agencies in this niche price):
- **Setup fee funds the build**, monthly retainer funds hosting, model/API
  costs, monitoring, and iteration — never price the monthly as pure profit
  with no ongoing work attached, churn follows fast if the client doesn't
  see continued value.
- Usage-based line items (SMS/voice minutes, API tokens) are usually passed
  through at a markup rather than bundled flat, once volume is unpredictable.
- A "done-for-you" build beats a "DIY course/template" sale for this ICP —
  these owners want it running, not something to configure themselves.

---

## 4. Tech Stack Reference

| Layer | Common choices |
|---|---|
| Orchestration | n8n (self-hosted, cheapest at scale), Make, Zapier |
| CRM / pipeline | GoHighLevel (dominant in this niche — calendar, SMS, pipeline, review requests all built in), HubSpot for higher-ticket clients |
| AI voice | Vapi, Retell AI, Bland AI |
| Telephony | Twilio |
| LLM | Claude or GPT-4/5-class model for drafting, classification, summarization |
| Ad data | Meta Marketing API (already wired up in `meta_proxy.py`), Google Ads API |
| Lead capture | Netlify Forms (already wired up via `/intake`), Typeform, native site forms |
| Hosting | Render (already configured via `render.yaml`), Railway, Fly.io |
| Dashboard front end | Static dashboard hitting the FastAPI proxy, or embed into GHL/Notion |

---

## 5. Delivery Process (repeatable per client)

1. **Discovery call (free):** map their current lead flow — where leads come
   from, who answers the phone, how long follow-up takes, how they currently
   track job profit (usually: they don't, or it's a spreadsheet nobody
   updates).
2. **Systems audit (1–2 days):** identify the 1–2 automations with the
   fastest visible payoff — almost always missed-call text-back and email
   auto-reply — sell the case study before building the rest.
3. **Build sprint (1–3 weeks depending on tier):** wire up call/email/CRM per
   Pillars 1–2, deploy the tracking backend per Pillar 3.
4. **Onboarding + handoff:** walk the owner through the dashboard, set
   approval thresholds (what the AI can autosend vs. what needs sign-off).
5. **30-day check-in:** tune based on real transcripts/emails — this is
   where most of the "why did it say that" issues surface.
6. **Ongoing retainer:** monthly optimization, new automations, reporting.

---

## 6. Selling the Agency Itself

Use the same playbook you're selling — the agency should be its own first
client:

- **Missed-call text-back + AI email reply on the agency's own number** —
  the pitch demos itself in the first call.
- **Cold outreach:** short Loom-style video showing a live example (a
  transcript of the AI voice agent booking a job, or a before/after of an
  inbox) beats a generic cold email every time in this niche.
- **Local lead gen:** target businesses that are visibly under-resourced —
  no website chat, slow Google review response, voicemail-only phone lines —
  those signals predict who needs this most.
- **Case study first, price second:** run the Starter tier at a reduced/free
  pilot for one flagship client per vertical (e.g., one HVAC company, one
  med-spa), get the before/after numbers (calls answered, leads converted,
  cost-per-booked-job), then use that case study to sell the same vertical.
- **Referral loop:** trades and local-service owners talk to each other
  constantly (trade associations, supplier counters, local networking
  groups) — a strong first result in one vertical tends to cascade.

---

## 7. Metrics That Matter

**For the client (what the dashboard should surface):**
- Calls answered vs. missed, and missed-call recovery rate (texted back → responded)
- Leads in → booked jobs (conversion rate)
- Cost per lead, cost per booked job (from ad spend, per Pillar 3)
- Revenue and **margin** per job, not just revenue
- Average response time to a new lead (email and call)

**For the agency (run the business on its own numbers):**
- Time-to-launch per client build
- Client retention / churn on monthly retainer
- Expansion revenue (Starter → Growth → Scale upgrades)
- Cost per client acquired vs. lifetime value

---

## 8. 90-Day Launch Roadmap

- **Days 1–15:** Pick one vertical (recommend starting with home services —
  highest urgency around missed calls, clearest ROI story). Build the
  Starter package end-to-end using this repo's proxy + a simple dashboard as
  the tracking piece. Deploy it on your own number/inbox first.
- **Days 16–30:** Land 1 pilot client at reduced rate in exchange for a case
  study and testimonial. Instrument everything — you need real before/after
  numbers.
- **Days 31–60:** Package the case study, start outreach (Loom + cold
  email/LinkedIn + local networking) targeting the same vertical. Sell 3–5
  Starter/Growth clients.
- **Days 61–90:** Introduce Scale tier once 2–3 clients are stable. Start
  building the Pillar 3 dashboard out further (job costing, multi-client
  reporting) since it's the hardest to copy and the stickiest module.

---

## 9. How This Repo Fits

- `meta_proxy.py` — the profit/job tracking backend (Pillar 3): ad spend,
  leads, and revenue from Meta, plus lead intake from Netlify forms.
- `render.yaml` — one-click deploy of that backend per client (each client
  gets their own instance/env vars, or this gets extended to a
  multi-tenant version keyed by client ID).
- `requirements.txt` — FastAPI + Uvicorn + httpx, minimal footprint, cheap
  to host per client on Render's free/starter tier.

**Natural next build steps** if you want to extend the codebase itself
(not done in this pass — flag if you want these implemented):
- A `/jobs` endpoint for manual job-cost entry (quoted price, materials,
  labor) so Pillar 3's margin-per-job number has a real data source.
- Multi-tenant support (per-client `account_id`/API key) so one deployment
  serves multiple agency clients instead of one instance per client.
- A minimal dashboard front end (static HTML/JS) that calls `/insights`,
  `/intake`, and the future `/jobs` endpoint to render the owner-facing view
  described in Pillar 3.
