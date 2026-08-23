const CONFIG_KEY = "perez_dashboard_config";
const LEAD_STATUSES = ["new", "contacted", "hot", "quoted", "won", "lost"];
const QUOTE_STATUSES = ["draft", "sent", "accepted", "declined", "expired"];
const VIEWS = ["overview", "leads", "calls", "quotes", "money", "settings"];

let leadsCache = [];
let catalogCache = [];

function getConfig() {
  try {
    return Object.assign({ backendUrl: "", apiKey: "" }, JSON.parse(localStorage.getItem(CONFIG_KEY)));
  } catch {
    return { backendUrl: "", apiKey: "" };
  }
}

function saveConfig(cfg) {
  localStorage.setItem(CONFIG_KEY, JSON.stringify(cfg));
}

function escapeHtml(str) {
  return String(str ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function safeHref(url) {
  return /^https?:\/\//i.test(url || "") ? url : null;
}

function money(n) {
  return `$${Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

async function api(path, options = {}) {
  const cfg = getConfig();
  if (!cfg.backendUrl) throw new Error("Set your backend URL in Settings first.");
  const url = cfg.backendUrl.replace(/\/$/, "") + path;
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  if (cfg.apiKey) headers["X-Api-Key"] = cfg.apiKey;

  let res;
  try {
    res = await fetch(url, Object.assign({}, options, { headers }));
  } catch {
    throw new Error("Couldn't reach the backend — check the URL in Settings and CORS_ORIGINS on the server.");
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const j = await res.json();
      detail = j.detail || detail;
    } catch { /* not JSON */ }
    throw new Error(`${res.status}: ${detail}`);
  }
  const ct = res.headers.get("content-type") || "";
  return ct.includes("application/json") ? res.json() : res.text();
}

function toast(message, kind = "info") {
  const root = document.getElementById("toast-root");
  const el = document.createElement("div");
  el.className = `toast${kind === "error" ? " toast-error" : ""}`;
  el.textContent = message;
  root.appendChild(el);
  requestAnimationFrame(() => el.classList.add("show"));
  setTimeout(() => {
    el.classList.remove("show");
    setTimeout(() => el.remove(), 250);
  }, 4500);
}

function openModal(title, bodyHTML) {
  const root = document.getElementById("modal-root");
  root.innerHTML = `
    <div class="modal-backdrop">
      <div class="modal">
        <div class="modal-header">
          <h3>${escapeHtml(title)}</h3>
          <button class="modal-close" aria-label="Close">&times;</button>
        </div>
        <div class="modal-body">${bodyHTML}</div>
      </div>
    </div>`;
  root.querySelector(".modal-close").addEventListener("click", closeModal);
  root.querySelector(".modal-backdrop").addEventListener("click", (e) => {
    if (e.target.classList.contains("modal-backdrop")) closeModal();
  });
}

function closeModal() {
  document.getElementById("modal-root").innerHTML = "";
}

async function refreshLeadsCache() {
  leadsCache = await api("/leads");
  return leadsCache;
}

async function refreshCatalogCache() {
  catalogCache = await api("/catalog");
  return catalogCache;
}

function leadLabel(id) {
  if (!id) return "—";
  const l = leadsCache.find((x) => x.id === id);
  return l ? (l.name || l.email || l.phone || `Lead #${id}`) : `Lead #${id}`;
}

function leadOptionsHTML() {
  return leadsCache
    .map((l) => `<option value="${l.id}">${escapeHtml(l.name || "(no name)")} — ${escapeHtml(l.email || l.phone || "")}</option>`)
    .join("");
}

// ---------------- Overview ----------------
async function loadOverview() {
  const start = document.getElementById("overview-start").value;
  const end = document.getElementById("overview-end").value;
  const qs = new URLSearchParams();
  if (start) qs.set("start", start);
  if (end) qs.set("end", end);
  const data = await api(`/profit/summary${qs.toString() ? "?" + qs.toString() : ""}`);

  document.getElementById("overview-cards").innerHTML = `
    <div class="card"><div class="card-label">Revenue</div><div class="card-value">${money(data.revenue)}</div></div>
    <div class="card"><div class="card-label">Expenses</div><div class="card-value">${money(data.expenses)}</div></div>
    <div class="card ${data.profit >= 0 ? "positive" : "negative"}"><div class="card-label">Profit</div><div class="card-value">${money(data.profit)}</div></div>
    <div class="card"><div class="card-label">Margin</div><div class="card-value">${data.margin_pct}%</div></div>
    <div class="card"><div class="card-label">Won Leads</div><div class="card-value">${data.won_leads}</div></div>
    <div class="card"><div class="card-label">Quote Win Rate</div><div class="card-value">${data.quote_win_rate_pct}%</div></div>
  `;

  const rows = Object.entries(data.expenses_by_category || {});
  document.getElementById("overview-categories").innerHTML = rows.length
    ? rows.map(([k, v]) => `<tr><td>${escapeHtml(k)}</td><td>${money(v)}</td></tr>`).join("")
    : `<tr><td colspan="2" class="empty">No expenses logged yet.</td></tr>`;
}

// ---------------- Leads ----------------
async function loadLeads() {
  await refreshLeadsCache();
  const statusFilter = document.getElementById("leads-status-filter").value;
  const rows = statusFilter ? leadsCache.filter((l) => l.status === statusFilter) : leadsCache;
  const tbody = document.getElementById("leads-tbody");

  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty">No leads yet.</td></tr>`;
    return;
  }

  tbody.innerHTML = rows.map((l) => `
    <tr>
      <td>${escapeHtml(l.name || "—")}</td>
      <td>${escapeHtml(l.email || "—")}</td>
      <td>${escapeHtml(l.phone || "—")}</td>
      <td>${escapeHtml(l.company || "—")}</td>
      <td>${escapeHtml(l.source)}</td>
      <td>
        <select data-lead-id="${l.id}" class="status-select status-${escapeHtml(l.status)}">
          ${LEAD_STATUSES.map((s) => `<option value="${s}" ${s === l.status ? "selected" : ""}>${s}</option>`).join("")}
        </select>
      </td>
      <td>${new Date(l.created_at).toLocaleDateString()}</td>
    </tr>`).join("");

  tbody.querySelectorAll(".status-select").forEach((sel) => {
    sel.addEventListener("change", async () => {
      try {
        await api(`/leads/${sel.dataset.leadId}`, { method: "PATCH", body: JSON.stringify({ status: sel.value }) });
        sel.className = `status-select status-${sel.value}`;
        toast("Lead updated");
      } catch (e) {
        toast(e.message, "error");
      }
    });
  });
}

function newLeadModal() {
  openModal("New Lead", `
    <form id="lead-form">
      <label>Name <input name="name" required></label>
      <label>Email <input name="email" type="email"></label>
      <label>Phone <input name="phone"></label>
      <label>Company <input name="company"></label>
      <label>Notes <textarea name="notes" rows="3"></textarea></label>
      <button type="submit" class="btn btn-primary">Create Lead</button>
    </form>`);

  document.getElementById("lead-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = Object.fromEntries(new FormData(e.target).entries());
    try {
      await api("/leads", { method: "POST", body: JSON.stringify(Object.assign(fd, { source: "manual" })) });
      closeModal();
      toast("Lead created");
      loadLeads();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

// ---------------- Calls ----------------
async function loadCalls() {
  if (!leadsCache.length) await refreshLeadsCache();
  const calls = await api("/calls");
  const tbody = document.getElementById("calls-tbody");

  if (!calls.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty">No calls logged yet.</td></tr>`;
    return;
  }

  tbody.innerHTML = calls.map((c) => `
    <tr>
      <td>${new Date(c.created_at).toLocaleString()}</td>
      <td>${escapeHtml(leadLabel(c.lead_id))}</td>
      <td>${escapeHtml(c.phone_number || "—")}</td>
      <td>${escapeHtml(c.provider || "—")}</td>
      <td><span class="badge outcome-${escapeHtml(c.outcome || "none")}">${escapeHtml(c.outcome || "—")}</span></td>
      <td><span class="badge sentiment-${escapeHtml(c.sentiment || "none")}">${escapeHtml(c.sentiment || "—")}</span></td>
      <td>${c.duration_seconds ? Math.round(c.duration_seconds / 60) + "m" : "—"}</td>
      <td><button class="btn btn-small" data-call-id="${c.id}">View</button></td>
    </tr>`).join("");

  tbody.querySelectorAll("[data-call-id]").forEach((btn) => {
    btn.addEventListener("click", () => viewCallModal(calls.find((c) => c.id == btn.dataset.callId)));
  });
}

function viewCallModal(call) {
  const rec = safeHref(call.recording_url);
  openModal(`Call — ${leadLabel(call.lead_id)}`, `
    <p><strong>Summary:</strong> ${escapeHtml(call.summary || "—")}</p>
    <p><strong>Transcript:</strong></p>
    <div class="transcript">${escapeHtml(call.transcript || "No transcript.")}</div>
    ${rec ? `<p style="margin-top:12px;"><a href="${escapeHtml(rec)}" target="_blank" rel="noopener">Recording</a></p>` : ""}
    <button class="btn" id="resummarize-btn" style="margin-top:12px;">Re-summarize with AI</button>`);

  document.getElementById("resummarize-btn").addEventListener("click", async () => {
    try {
      await api(`/calls/${call.id}/resummarize`, { method: "POST" });
      toast("Call re-summarized");
      closeModal();
      loadCalls();
    } catch (e) {
      toast(e.message, "error");
    }
  });
}

function newCallModal() {
  openModal("Log a Call", `
    <form id="call-form">
      <label>Lead
        <select name="lead_id"><option value="">— none / match by phone —</option>${leadOptionsHTML()}</select>
      </label>
      <label>Phone <input name="phone_number"></label>
      <label>Outcome
        <select name="outcome">
          <option value="">—</option>
          <option value="interested">interested</option>
          <option value="not_interested">not_interested</option>
          <option value="callback">callback</option>
          <option value="voicemail">voicemail</option>
          <option value="booked">booked</option>
        </select>
      </label>
      <label>Duration (seconds) <input name="duration_seconds" type="number" min="0"></label>
      <label>Transcript / Notes <textarea name="transcript" rows="4"></textarea></label>
      <button type="submit" class="btn btn-primary">Save Call</button>
    </form>`);

  document.getElementById("call-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = Object.fromEntries(new FormData(e.target).entries());
    if (fd.lead_id) fd.lead_id = Number(fd.lead_id); else delete fd.lead_id;
    if (fd.duration_seconds) fd.duration_seconds = Number(fd.duration_seconds); else delete fd.duration_seconds;
    if (!fd.outcome) delete fd.outcome;
    try {
      await api("/calls", { method: "POST", body: JSON.stringify(fd) });
      closeModal();
      toast("Call logged");
      loadCalls();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

// ---------------- Quotes ----------------
async function loadQuotes() {
  if (!leadsCache.length) await refreshLeadsCache();
  const quotes = await api("/quotes");
  const tbody = document.getElementById("quotes-tbody");

  if (!quotes.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty">No quotes yet.</td></tr>`;
    return;
  }

  tbody.innerHTML = quotes.map((q) => `
    <tr>
      <td>#${q.id}</td>
      <td>${escapeHtml(leadLabel(q.lead_id))}</td>
      <td>${escapeHtml(q.kind)}</td>
      <td>${escapeHtml(q.title || "—")}</td>
      <td>${money(q.total)}</td>
      <td>
        <select data-quote-id="${q.id}" class="status-select status-${escapeHtml(q.status)}">
          ${QUOTE_STATUSES.map((s) => `<option value="${s}" ${s === q.status ? "selected" : ""}>${s}</option>`).join("")}
        </select>
      </td>
      <td>
        <button class="btn btn-small" data-action="pdf" data-quote-id="${q.id}">PDF</button>
        <button class="btn btn-small" data-action="send" data-quote-id="${q.id}">Send</button>
      </td>
    </tr>`).join("");

  tbody.querySelectorAll('[data-action="pdf"]').forEach((btn) => btn.addEventListener("click", () => openQuotePdf(btn.dataset.quoteId)));
  tbody.querySelectorAll('[data-action="send"]').forEach((btn) => btn.addEventListener("click", () => sendQuote(btn.dataset.quoteId)));
  tbody.querySelectorAll(".status-select").forEach((sel) => sel.addEventListener("change", () => updateQuoteStatus(sel)));
}

function openQuotePdf(id) {
  const cfg = getConfig();
  const url = `${cfg.backendUrl.replace(/\/$/, "")}/quotes/${id}/pdf?key=${encodeURIComponent(cfg.apiKey || "")}`;
  window.open(url, "_blank", "noopener");
}

async function sendQuote(id) {
  if (!confirm("Email this quote/proposal to the lead now?")) return;
  try {
    await api(`/quotes/${id}/send`, { method: "POST" });
    toast("Sent");
    loadQuotes();
  } catch (e) {
    toast(e.message, "error");
  }
}

async function updateQuoteStatus(sel) {
  const status = sel.value;
  if (status === "accepted" && !confirm("Mark accepted? This logs revenue and emails a thank-you note.")) {
    loadQuotes();
    return;
  }
  try {
    await api(`/quotes/${sel.dataset.quoteId}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
    toast("Quote updated");
    loadQuotes();
  } catch (e) {
    toast(e.message, "error");
  }
}

async function newQuoteModal() {
  if (!leadsCache.length) await refreshLeadsCache();
  if (!leadsCache.length) {
    toast("Add a lead first — quotes need one to attach to.", "error");
    return;
  }
  if (!catalogCache.length) { try { await refreshCatalogCache(); } catch { /* optional */ } }

  openModal("New Quote / Proposal", `
    <form id="quote-form">
      <label>Lead <select name="lead_id" required>${leadOptionsHTML()}</select></label>
      <label>Type
        <select name="kind"><option value="quote">Quote</option><option value="proposal">Proposal</option></select>
      </label>
      <label>Title <input name="title" placeholder="e.g. SEO Package"></label>

      <div id="quote-items"></div>
      <div class="quote-item-controls">
        <button type="button" class="btn btn-small" id="add-item-btn">+ Line Item</button>
        ${catalogCache.length ? `
          <select id="catalog-picker">
            <option value="">Add from catalog…</option>
            ${catalogCache.map((c) => `<option value="${c.id}">${escapeHtml(c.name)} — ${money(c.unit_price)}/${escapeHtml(c.unit)}</option>`).join("")}
          </select>` : ""}
      </div>

      <div class="ai-draft">
        <input id="ai-brief" placeholder="Describe the project for an AI-drafted quote (optional)">
        <button type="button" class="btn btn-small" id="ai-draft-btn">Draft with AI</button>
      </div>

      <label>Tax rate % <input name="tax_rate" type="number" step="0.01" placeholder="0"></label>
      <label>Notes <textarea name="notes" rows="2"></textarea></label>
      <div class="quote-total">Total: <strong id="quote-total-preview">$0.00</strong></div>
      <button type="submit" class="btn btn-primary">Create</button>
    </form>`);

  const itemsRoot = document.getElementById("quote-items");
  const taxInput = document.querySelector('#quote-form [name="tax_rate"]');

  function updateTotalPreview() {
    let subtotal = 0;
    itemsRoot.querySelectorAll(".quote-item-row").forEach((row) => {
      const qty = parseFloat(row.querySelector(".qi-qty").value) || 0;
      const price = parseFloat(row.querySelector(".qi-price").value) || 0;
      subtotal += qty * price;
    });
    const taxRate = parseFloat(taxInput.value) || 0;
    document.getElementById("quote-total-preview").textContent = money(subtotal * (1 + taxRate / 100));
  }

  function addItemRow(item) {
    item = item || { name: "", description: "", qty: 1, unit_price: 0 };
    const row = document.createElement("div");
    row.className = "quote-item-row";
    row.innerHTML = `
      <input class="qi-name" placeholder="Item name" value="${escapeHtml(item.name)}">
      <input class="qi-desc" placeholder="Description" value="${escapeHtml(item.description || "")}">
      <input class="qi-qty" type="number" min="0" step="0.01" value="${item.qty}">
      <input class="qi-price" type="number" min="0" step="0.01" value="${item.unit_price}">
      <button type="button" class="btn btn-small btn-danger qi-remove">&times;</button>`;
    row.querySelector(".qi-remove").addEventListener("click", () => { row.remove(); updateTotalPreview(); });
    row.querySelectorAll(".qi-qty, .qi-price").forEach((inp) => inp.addEventListener("input", updateTotalPreview));
    itemsRoot.appendChild(row);
    updateTotalPreview();
  }

  addItemRow();
  document.getElementById("add-item-btn").addEventListener("click", () => addItemRow());
  taxInput.addEventListener("input", updateTotalPreview);

  const catalogPicker = document.getElementById("catalog-picker");
  if (catalogPicker) {
    catalogPicker.addEventListener("change", () => {
      const item = catalogCache.find((c) => c.id == catalogPicker.value);
      if (item) addItemRow({ name: item.name, description: item.description, qty: 1, unit_price: item.unit_price });
      catalogPicker.value = "";
    });
  }

  document.getElementById("ai-draft-btn").addEventListener("click", async () => {
    const brief = document.getElementById("ai-brief").value.trim();
    if (!brief) { toast("Describe the project first", "error"); return; }
    try {
      const items = await api("/quotes/draft-ai", { method: "POST", body: JSON.stringify({ brief }) });
      items.forEach(addItemRow);
      toast("AI draft added — review before saving");
    } catch (e) {
      toast(e.message, "error");
    }
  });

  document.getElementById("quote-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.target;
    const items = [...itemsRoot.querySelectorAll(".quote-item-row")]
      .map((row) => ({
        name: row.querySelector(".qi-name").value,
        description: row.querySelector(".qi-desc").value,
        qty: parseFloat(row.querySelector(".qi-qty").value) || 0,
        unit_price: parseFloat(row.querySelector(".qi-price").value) || 0,
      }))
      .filter((i) => i.name);

    if (!items.length) { toast("Add at least one line item", "error"); return; }

    const payload = {
      lead_id: Number(form.lead_id.value),
      kind: form.kind.value,
      title: form.title.value,
      items,
      notes: form.notes.value,
    };
    if (form.tax_rate.value) payload.tax_rate = parseFloat(form.tax_rate.value);

    try {
      await api("/quotes", { method: "POST", body: JSON.stringify(payload) });
      closeModal();
      toast("Quote created");
      loadQuotes();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

// ---------------- Money ----------------
async function loadMoney() {
  if (!leadsCache.length) await refreshLeadsCache();
  const [expenses, revenue] = await Promise.all([api("/expenses"), api("/revenue")]);

  document.getElementById("expenses-tbody").innerHTML = expenses.length
    ? expenses.map((x) => `<tr><td>${new Date(x.date).toLocaleDateString()}</td><td>${escapeHtml(x.category)}</td><td>${escapeHtml(x.description || "—")}</td><td>${money(x.amount)}</td></tr>`).join("")
    : `<tr><td colspan="4" class="empty">No expenses yet.</td></tr>`;

  document.getElementById("revenue-tbody").innerHTML = revenue.length
    ? revenue.map((x) => `<tr><td>${new Date(x.date).toLocaleDateString()}</td><td>${escapeHtml(x.description || "—")}</td><td>${escapeHtml(leadLabel(x.lead_id))}</td><td>${money(x.amount)}</td></tr>`).join("")
    : `<tr><td colspan="4" class="empty">No revenue logged yet.</td></tr>`;

  await refreshCatalogCache();
  const catalogTbody = document.getElementById("catalog-tbody");
  catalogTbody.innerHTML = catalogCache.length
    ? catalogCache.map((c) => `
      <tr>
        <td>${escapeHtml(c.name)}</td><td>${escapeHtml(c.description || "—")}</td>
        <td>${money(c.unit_price)}</td><td>${escapeHtml(c.unit)}</td>
        <td><button class="btn btn-small btn-danger" data-catalog-id="${c.id}">Delete</button></td>
      </tr>`).join("")
    : `<tr><td colspan="5" class="empty">No catalog items yet.</td></tr>`;

  catalogTbody.querySelectorAll("[data-catalog-id]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!confirm("Delete this catalog item?")) return;
      try {
        await api(`/catalog/${btn.dataset.catalogId}`, { method: "DELETE" });
        loadMoney();
      } catch (e) {
        toast(e.message, "error");
      }
    });
  });
}

function newExpenseModal() {
  openModal("New Expense", `
    <form id="expense-form">
      <label>Category <input name="category" value="general" required></label>
      <label>Description <input name="description"></label>
      <label>Amount <input name="amount" type="number" step="0.01" min="0" required></label>
      <label>Date <input name="date" type="date"></label>
      <button type="submit" class="btn btn-primary">Add Expense</button>
    </form>`);

  document.getElementById("expense-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = Object.fromEntries(new FormData(e.target).entries());
    fd.amount = parseFloat(fd.amount);
    if (!fd.date) delete fd.date;
    try {
      await api("/expenses", { method: "POST", body: JSON.stringify(fd) });
      closeModal();
      toast("Expense added");
      loadMoney();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

function newRevenueModal() {
  openModal("New Revenue Entry", `
    <form id="revenue-form">
      <label>Lead <select name="lead_id"><option value="">—</option>${leadOptionsHTML()}</select></label>
      <label>Description <input name="description"></label>
      <label>Amount <input name="amount" type="number" step="0.01" min="0" required></label>
      <label>Date <input name="date" type="date"></label>
      <button type="submit" class="btn btn-primary">Add Revenue</button>
    </form>`);

  document.getElementById("revenue-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = Object.fromEntries(new FormData(e.target).entries());
    fd.amount = parseFloat(fd.amount);
    if (fd.lead_id) fd.lead_id = Number(fd.lead_id); else delete fd.lead_id;
    if (!fd.date) delete fd.date;
    try {
      await api("/revenue", { method: "POST", body: JSON.stringify(fd) });
      closeModal();
      toast("Revenue added");
      loadMoney();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

function newCatalogModal() {
  openModal("New Catalog Item", `
    <form id="catalog-form">
      <label>Name <input name="name" required></label>
      <label>Description <input name="description"></label>
      <label>Unit price <input name="unit_price" type="number" step="0.01" min="0" required></label>
      <label>Unit
        <select name="unit"><option value="flat">flat</option><option value="hour">hour</option><option value="month">month</option></select>
      </label>
      <button type="submit" class="btn btn-primary">Add Item</button>
    </form>`);

  document.getElementById("catalog-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = Object.fromEntries(new FormData(e.target).entries());
    fd.unit_price = parseFloat(fd.unit_price);
    try {
      await api("/catalog", { method: "POST", body: JSON.stringify(fd) });
      closeModal();
      toast("Catalog item added");
      loadMoney();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

async function runFollowupsNow() {
  try {
    const res = await api("/email/run-followups", { method: "POST" });
    toast(`Follow-ups: ${res.sent} sent, ${res.skipped} skipped, ${res.failed} failed`);
  } catch (e) {
    toast(e.message, "error");
  }
}

// ---------------- Connection / routing ----------------
async function checkConnection() {
  const dot = document.getElementById("connection-dot");
  const label = document.getElementById("connection-label");
  const cfg = getConfig();
  if (!cfg.backendUrl) {
    dot.className = "dot dot-off";
    label.textContent = "Not configured";
    return;
  }
  try {
    await api("/");
    dot.className = "dot dot-on";
    label.textContent = "Connected";
  } catch {
    dot.className = "dot dot-off";
    label.textContent = "Disconnected";
  }
}

const loaders = {
  overview: loadOverview,
  leads: loadLeads,
  calls: loadCalls,
  quotes: loadQuotes,
  money: loadMoney,
  settings: null,
};

function showView(name) {
  if (!VIEWS.includes(name)) name = "overview";
  VIEWS.forEach((v) => document.getElementById(`view-${v}`).classList.toggle("hidden", v !== name));
  document.querySelectorAll(".nav-link").forEach((a) => a.classList.toggle("active", a.dataset.view === name));
  history.replaceState(null, "", `#${name}`);
  const loader = loaders[name];
  if (loader) loader().catch((err) => toast(err.message, "error"));
}

function init() {
  document.querySelectorAll(".nav-link").forEach((a) => {
    a.addEventListener("click", (e) => {
      e.preventDefault();
      showView(a.dataset.view);
    });
  });

  document.getElementById("new-lead-btn").addEventListener("click", newLeadModal);
  document.getElementById("new-call-btn").addEventListener("click", newCallModal);
  document.getElementById("new-quote-btn").addEventListener("click", newQuoteModal);
  document.getElementById("new-expense-btn").addEventListener("click", newExpenseModal);
  document.getElementById("new-revenue-btn").addEventListener("click", newRevenueModal);
  document.getElementById("new-catalog-btn").addEventListener("click", newCatalogModal);
  document.getElementById("run-followups-btn").addEventListener("click", runFollowupsNow);
  document.getElementById("leads-status-filter").addEventListener("change", () => loadLeads().catch((e) => toast(e.message, "error")));
  document.getElementById("overview-filter-btn").addEventListener("click", () => loadOverview().catch((e) => toast(e.message, "error")));

  const cfg = getConfig();
  document.getElementById("settings-backend-url").value = cfg.backendUrl || "";
  document.getElementById("settings-api-key").value = cfg.apiKey || "";
  document.getElementById("settings-form").addEventListener("submit", (e) => {
    e.preventDefault();
    saveConfig({
      backendUrl: document.getElementById("settings-backend-url").value.trim().replace(/\/$/, ""),
      apiKey: document.getElementById("settings-api-key").value.trim(),
    });
    toast("Settings saved");
    checkConnection();
  });

  showView(location.hash.slice(1) || "overview");
  checkConnection();
}

document.addEventListener("DOMContentLoaded", init);
