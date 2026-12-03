"use strict";

const { YEAR, TIMEZONE } = window.CONFIG;

const $ = (id) => document.getElementById(id);
const calendar = $("calendar");
const messageEl = $("message");

// Local-only hooks from dev.js (never deployed). Empty in production.
const DEV = window.DEV || {};

// Everything this page saves on the device starts with this prefix (the year keeps seasons apart).
const PREFIX = `advent:${YEAR}:`;
const leadsUrl = () => "leads.sealed";

// ---- Dates: "today" in the configured time zone (or the device's) as a number, e.g. 20261203 ----
// A mistyped TIMEZONE in config.js would make Intl throw and leave the page blank, so fall back to the
// device's own time zone and say so on the page.
let tzValid = true;
const dateFormat = (() => {
  const opts = { year: "numeric", month: "2-digit", day: "2-digit" };
  if (TIMEZONE) {
    try { return new Intl.DateTimeFormat("en-CA", { ...opts, timeZone: TIMEZONE }); }
    catch { tzValid = false; }
  }
  return new Intl.DateTimeFormat("en-CA", opts);
})();
function todayNum() {
  if (DEV.today) return DEV.today;
  const parts = dateFormat.formatToParts(new Date());
  const get = (t) => parts.find((p) => p.type === t).value;
  return Number(get("year") + get("month") + get("day"));
}
const doorDate = (day) => YEAR * 10000 + 1200 + day; // Dec <day>, 00:00 in that time zone
const isUnlocked = (day) => todayNum() >= doorDate(day);

// ---- Opened-door memory (per device; storage can fail, so always guard) ---------------------
const OPENED_KEY = `${PREFIX}opened`;
function readOpened() {
  try { return new Set(JSON.parse(localStorage.getItem(OPENED_KEY) || "[]")); }
  catch { return new Set(); }
}
function markOpened(day) {
  try {
    const s = readOpened(); s.add(day);
    localStorage.setItem(OPENED_KEY, JSON.stringify([...s]));
  } catch { /* fine: the door just won't remember */ }
}

// ---- Loading + decoding one file, on demand --------------------------------------------------
async function loadLeads() {
  const res = await fetch(leadsUrl(), { cache: "no-store" });
  if (!res.ok) throw new Error(res.status === 404 ? "notfound" : "network");
  const b64 = (await res.text()).trim();
  const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  return JSON.parse(await new Response(stream).text());
}

// Decode only when a door is opened, keep just that door, drop the rest.
async function loadDoor(day) {
  const file = await loadLeads();
  const door = (file.doors || []).find((d) => d.day === day);
  if (!door) throw new Error("nodoor");
  return door.lead;
}
const leadKey = (day, lead) => (lead && lead.id) || `day-${day}`;

// ---- Rendering --------------------------------------------------------------------------------
const MONTH_DAY = (day) => `Dec ${day}`;
const BEHIND = ["🎁", "⛄", "🎄", "⭐", "🔔", "🍪", "🦌", "❄️", "🧦", "🕯️"];

function buildCalendar() {
  calendar.replaceChildren();
  const opened = readOpened();
  const today = todayNum();
  for (let day = 1; day <= 25; day++) {
    const unlocked = today >= doorDate(day);
    const li = document.createElement("li");
    li.className = "cell " + (unlocked ? "unlocked" : "locked");
    if (today === doorDate(day)) li.classList.add("today");
    if (unlocked && opened.has(day)) li.classList.add("open");
    li.dataset.day = day;

    const behind = document.createElement("div");
    behind.className = "behind";
    behind.textContent = BEHIND[day % BEHIND.length];

    const door = document.createElement("button");
    door.type = "button";
    door.className = "door";
    door.setAttribute("aria-label", unlocked ? `Open door ${day}` : `Door ${day}, locked until ${MONTH_DAY(day)}`);

    const num = document.createElement("span");
    num.className = "num";
    num.textContent = day;
    door.append(num);
    if (!unlocked) {
      const date = document.createElement("span");
      date.className = "date"; date.textContent = MONTH_DAY(day);
      const lock = document.createElement("span");
      lock.className = "lock"; lock.textContent = "🔒";
      door.append(date, lock);
    }
    // Listen on the whole cell: an opened door swings out of the way, so clicks land on what's behind it.
    // Keyboard presses on the button bubble up to here too.
    li.addEventListener("click", () => onDoorClick(day, li, door));
    li.append(behind, door);
    calendar.append(li);
  }
}

function showMessage(text) {
  messageEl.textContent = text;
  messageEl.hidden = !text;
}

function sparkle(el) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const r = el.getBoundingClientRect();
  const x = r.left + r.width / 2, y = r.top + r.height / 2;
  for (let i = 0; i < 12; i++) {
    const s = document.createElement("span");
    s.className = "spark";
    s.textContent = ["✨", "❄️", "⭐", "🎄", "🎁"][i % 5];
    const a = (Math.PI * 2 * i) / 12, d = 50 + Math.random() * 50;
    s.style.cssText = `left:${x}px;top:${y}px;--dx:${Math.cos(a) * d}px;--dy:${Math.sin(a) * d - 20}px;--rot:${Math.random() * 360 - 180}deg`;
    document.body.append(s);
    setTimeout(() => s.remove(), 1000);
  }
}

async function onDoorClick(day, cell, doorBtn) {
  if (!isUnlocked(day)) {
    doorBtn.classList.remove("shake"); void doorBtn.offsetWidth; doorBtn.classList.add("shake");
    showMessage(`Door ${day} opens ${MONTH_DAY(day)}. No peeking! 🎅`);
    return;
  }
  showMessage("");
  const firstOpen = !cell.classList.contains("open");
  cell.classList.add("open");
  if (firstOpen) sparkle(cell);
  try {
    const lead = await loadDoor(day);
    markOpened(day);
    setTimeout(() => showDossier(day, lead), firstOpen ? 650 : 0);
  } catch (err) {
    if (firstOpen) cell.classList.remove("open");
    showMessage(err.message === "network"
      ? "Couldn't reach the calendar. Check your connection and try again."
      : "This door didn't load. Try again.");
  }
}

// ---- Dossier ------------------------------------------------------------------------------------
// Everything below uses textContent only. A value becomes a link only if it starts with https://.
const dialog = $("dossier");
const content = $("dossier-content");

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null && text !== "") n.textContent = text;
  return n;
}
const has = (v) => typeof v === "string" ? v.trim() !== "" : v != null;
const isHttps = (v) => typeof v === "string" && v.startsWith("https://");

// Plain text, or a link when the whole value is an https:// URL.
function textOrLink(value) {
  const s = String(value).trim();
  if (!isHttps(s) || /\s/.test(s)) return document.createTextNode(s);
  const a = el("a", null, s);
  a.href = s; a.target = "_blank"; a.rel = "noopener noreferrer";
  return a;
}

function section(title, ...nodes) {
  const kids = nodes.filter(Boolean);
  if (!kids.length) return null;
  const s = el("section", "sec");
  s.append(el("h3", null, title), ...kids);
  return s;
}
const para = (v) => (has(v) ? el("p", "para", v) : null);

function contactCard(label, c) {
  if (!c) return null;
  const card = el("div", "contact");
  const head = el("div", "contact-head");
  head.append(el("strong", null, c.name || "(name not found)"));
  if (has(c.title)) head.append(el("span", "muted", ` · ${c.title}`));
  card.append(el("div", "label", label), head);
  if (c.confidence === "likely") {
    card.append(el("div", "check", "Likely, not confirmed. Check before sending."));
  } else if (c.confidence === "confirmed") {
    card.append(el("div", "ok", "Confirmed"));
  }
  if (Array.isArray(c.channels) && c.channels.length) {
    const ul = el("ul", "channels");
    for (const ch of c.channels) { const li = el("li"); li.append(textOrLink(ch)); ul.append(li); }
    card.append(ul);
  }
  if (has(c.source)) {
    const src = el("div", "muted small"); src.append("Source: ", textOrLink(c.source)); card.append(src);
  }
  return card;
}

function signalList(signals) {
  if (!Array.isArray(signals) || !signals.length) return null;
  const ul = el("ul", "signals");
  for (const s of signals) {
    const li = el("li");
    li.append(el("span", null, s.desc || ""));
    if (has(s.date)) li.append(el("span", "muted small", `  ${s.date}`));
    if (has(s.url)) { li.append(el("br")); const a = textOrLink(s.url); li.append(a); }
    ul.append(li);
  }
  return ul;
}

const HOLIDAY_NOTE = "Research and draft today; if they look closed for the holidays, send after Jan 4.";

function showDossier(day, lead) {
  content.replaceChildren();

  const top = el("header", "d-top");
  top.append(el("div", "d-day", `Door ${day} · Dec ${day}`));
  const h = el("h2", null, lead.company || "(untitled)"); h.id = "dossier-title";
  top.append(h);
  const chips = el("div", "chips");
  if (has(lead.door_category)) chips.append(el("span", "chip", lead.door_category));
  if (lead.warm) chips.append(el("span", "chip warm", "Warm lead"));
  if (chips.childNodes.length) top.append(chips);
  const meta = [lead.location, lead.size].filter(has).join(" · ");
  if (meta) top.append(el("p", "muted", meta));
  if (has(lead.website)) { const p = el("p", "small"); p.append(textOrLink(lead.website)); top.append(p); }
  content.append(top);

  if (day >= 22 && day <= 25) content.append(el("p", "holiday", `🎄 ${HOLIDAY_NOTE}`));

  const offer = el("div", "offer");
  if (has(lead.offer)) { offer.append(el("div", "label", "Pitch this")); offer.append(el("p", "big", lead.offer)); }
  if (has(lead.fallback_offer)) offer.append(el("p", "muted small", `Backup pitch: ${lead.fallback_offer}`));
  if (offer.childNodes.length) content.append(offer);

  const contacts = el("div", "contacts");
  const c1 = contactCard("Reach out to", lead.primary), c2 = contactCard("Backup contact", lead.backup);
  if (c1) contacts.append(c1);
  if (c2) contacts.append(c2);
  const gen = has(lead.general_contact) ? el("p", "small", `General contact: ${lead.general_contact}`) : null;
  const contactSec = section("Who to contact", contacts.childNodes.length ? contacts : null, gen);

  const parts = [
    section("Why this lead", para(lead.why)),
    section("The pitch", para(lead.pitch)),
    section("How to open", para(lead.opening_angle)),
    contactSec,
    lead.warm ? section("Warm connection", para(lead.warm_angle || "Yes")) : null,
    section("Signals (the evidence)", signalList(lead.signals)),
    section("Background", para(lead.background)),
    has(lead.watch_out) ? section("Watch out", para(lead.watch_out)) : null,
  ];
  for (const p of parts) if (p) content.append(p);
  if (parts[7]) parts[7].classList.add("watch");

  content.append(buildFeedback(day, lead));

  dialog.scrollTop = 0;
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}
$("dossier-close").addEventListener("click", () => dialog.close());

// ---- Feedback form -------------------------------------------------------------------------------
// Every submission is saved in this browser (localStorage) under the lead's id, and also sent to
// FEEDBACK_URL if one is set. One record shape everywhere: see docs/feedback-format.md.
const { FEEDBACK_URL, FEEDBACK_SECRET, STATUSES, CHANNELS, WHY_MAX } = window.CONFIG;
const fbKey = (leadId) => `${PREFIX}fb:${leadId}`;

function readFb(leadId) {
  try { return JSON.parse(localStorage.getItem(fbKey(leadId)) || "null"); } catch { return null; }
}
function writeFb(leadId, rec) {
  try { localStorage.setItem(fbKey(leadId), JSON.stringify(rec)); return true; } catch { return false; }
}

// Used by the Export button: the newest saved record for every lead on this device.
function allFeedback() {
  const out = [];
  try {
    for (const k of Object.keys(localStorage)) {
      if (!k.startsWith(`${PREFIX}fb:`)) continue;
      const rec = JSON.parse(localStorage.getItem(k) || "null");
      if (rec && rec.payload) out.push(rec.payload);
    }
  } catch { /* storage unavailable: export what we found */ }
  return out.sort((a, b) => a.day - b.day);
}

async function sendFeedback(payload) {
  let res;
  try {
    res = await fetch(FEEDBACK_URL, {
      method: "POST",
      // text/plain avoids a CORS preflight, which Apps Script can't answer.
      headers: { "Content-Type": "text/plain;charset=utf-8" },
      body: JSON.stringify(FEEDBACK_SECRET ? { ...payload, secret: FEEDBACK_SECRET } : payload),
    });
  } catch { throw new Error("network"); }
  let data = null;
  try { data = await res.json(); } catch { /* fall through */ }
  if (!data || data.ok !== true) throw new Error("rejected");
}

function selectField(label, name, options) {
  const wrap = el("label", "field");
  wrap.append(el("span", "label", label));
  const sel = el("select"); sel.name = name;
  for (const o of options) { const op = el("option", null, o); op.value = o; sel.append(op); }
  wrap.append(sel);
  return wrap;
}

function buildFeedback(day, lead) {
  const leadId = leadKey(day, lead);
  const saved = readFb(leadId);
  const form = el("form", "fb");
  form.noValidate = true;
  form.append(el("h3", null, "How did this lead land?"));

  // Rating 1-5
  const rating = el("fieldset", "rating");
  rating.append(el("legend", "label", "Rating (1 = not a fit, 5 = great)"));
  const stars = el("div", "stars");
  for (let n = 1; n <= 5; n++) {
    const lab = el("label");
    const inp = el("input"); inp.type = "radio"; inp.name = "rating"; inp.value = String(n);
    lab.append(inp, el("span", null, `${n}★`));
    stars.append(lab);
  }
  rating.append(stars);
  form.append(rating);

  // Why
  const whyWrap = el("label", "field");
  whyWrap.append(el("span", "label", "Why / why not"));
  const why = el("textarea"); why.name = "why"; why.rows = 4; why.maxLength = WHY_MAX;
  why.placeholder = "What worked or didn't? Anything that would help find better leads.";
  const count = el("span", "muted small", `0 / ${WHY_MAX}`);
  why.addEventListener("input", () => { count.textContent = `${why.value.length} / ${WHY_MAX}`; });
  whyWrap.append(why, count);
  form.append(whyWrap);

  const row = el("div", "row");
  row.append(selectField("Outreach status", "status", STATUSES), selectField("Channel", "channel", CHANNELS));
  form.append(row);

  const btn = el("button", "send", FEEDBACK_URL ? "Send" : "Save"); btn.type = "submit";
  const out = el("p", "result"); out.setAttribute("role", "status"); out.setAttribute("aria-live", "polite");
  form.append(btn, out);

  const setOut = (text, kind) => { out.textContent = text; out.className = "result " + (kind || ""); };
  const when = (iso) => new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });

  // Pre-fill from this device's last submission
  if (saved && saved.payload) {
    const p = saved.payload;
    const r = form.querySelector(`input[name=rating][value="${Number(p.rating)}"]`);
    if (r) r.checked = true;
    why.value = typeof p.why === "string" ? p.why.slice(0, WHY_MAX) : "";
    count.textContent = `${why.value.length} / ${WHY_MAX}`;
    if (STATUSES.includes(p.status)) form.status.value = p.status;
    if (CHANNELS.includes(p.channel)) form.channel.value = p.channel;
    btn.textContent = "Update";
    if (!FEEDBACK_URL || saved.sent) setOut(`✓ ${FEEDBACK_URL ? "Sent" : "Saved on this device"} ${when(saved.sentAt || p.sentAt)}`, "ok");
    else setOut("Saved on this device but not sent yet. Tap Send to try again.", "warn");
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const picked = form.querySelector("input[name=rating]:checked");
    if (!picked) { setOut("Pick a rating from 1 to 5 first.", "warn"); return; }
    const payload = {
      day, lead_id: leadId,
      rating: Number(picked.value),
      why: why.value.slice(0, WHY_MAX),
      status: form.status.value,
      channel: form.channel.value,
      sentAt: new Date().toISOString(),
    };
    const stored = writeFb(leadId, { payload, sent: false });
    btn.disabled = true;
    try {
      if (!FEEDBACK_URL) {
        // Device-only mode: saving is the whole job.
        if (!stored) throw new Error("storage");
        setOut(`✓ Saved on this device. (${when(payload.sentAt)})`, "ok");
      } else {
        setOut("Sending…");
        await sendFeedback(payload);
        writeFb(leadId, { payload, sent: true, sentAt: payload.sentAt });
        setOut(`✓ Sent! Thank you. (${when(payload.sentAt)})`, "ok");
      }
      btn.textContent = "Update";
    } catch (err) {
      setOut(err.message === "storage"
        ? "Couldn't save: this browser blocks storage (private window?). Copy your notes somewhere safe."
        : "Couldn't send. Saved on this device. Tap Send to try again.", "warn");
    } finally {
      btn.disabled = false;
    }
  });
  return form;
}
// Close on a backdrop click only: the press and the release must both land outside the panel.
// (A click "on the dialog" also fires for its scrollbar, and for a text selection that starts
// in the textarea and ends past the panel's edge; neither should throw away what's being typed.)
const outsidePanel = (e) => {
  const r = dialog.getBoundingClientRect();
  return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
};
let pressedOnBackdrop = false;
dialog.addEventListener("pointerdown", (e) => { pressedOnBackdrop = e.target === dialog && outsidePanel(e); });
dialog.addEventListener("click", (e) => {
  if (pressedOnBackdrop && e.target === dialog && outsidePanel(e)) dialog.close();
  pressedOnBackdrop = false;
});

// ---- Export: download every saved rating on this device as feedback.json -----------------------
$("export").addEventListener("click", () => {
  const items = allFeedback();
  if (!items.length) { showMessage("No feedback saved on this device yet."); return; }
  showMessage("");
  const blob = new Blob([JSON.stringify({ year: YEAR, feedback: items }, null, 1)], { type: "application/json" });
  const a = el("a"); a.href = URL.createObjectURL(blob); a.download = "feedback.json";
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});

// ---- Snow -------------------------------------------------------------------------------------
function startSnow() {
  const canvas = $("snow"), ctx = canvas.getContext("2d");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let w, h, flakes = [];
  const resize = () => {
    const dpr = window.devicePixelRatio || 1;
    w = canvas.width = innerWidth * dpr; h = canvas.height = innerHeight * dpr;
    flakes = Array.from({ length: innerWidth < 500 ? 55 : 110 }, () => ({
      x: Math.random() * w, y: Math.random() * h, r: (1 + Math.random() * 2.8) * dpr,
      v: (0.4 + Math.random() * 1.1) * dpr, p: Math.random() * 6.28,
    }));
  };
  resize(); addEventListener("resize", resize);
  let t = 0;
  (function frame() {
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "rgba(255,255,255,.9)";
    t += 0.01;
    for (const f of flakes) {
      if (!still) { f.y += f.v; f.x += Math.sin(t + f.p) * 0.5 * (f.r / 2); }
      if (f.y > h + 5) { f.y = -5; f.x = Math.random() * w; }
      ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, 6.28); ctx.fill();
    }
    if (!still) requestAnimationFrame(frame);
  })();
}

const COMPANY = (window.CONFIG.COMPANY || "").trim();
if (window.CONFIG.CREDIT === false) $("credit").remove();
if (COMPANY) {
  $("brand").textContent = COMPANY;
  $("brand").hidden = false;
  document.title = `${COMPANY} · Lead Advent Calendar`;
}

// ---- Boot ---------------------------------------------------------------------------------------
startSnow();
{
  $("fineprint").textContent += ` Doors open at midnight ${TIMEZONE && tzValid ? `in ${TIMEZONE}` : "in your time zone"}.`;
  if (!tzValid) showMessage(`TIMEZONE "${TIMEZONE}" in site/config.js isn't a valid time zone name, so your device's time zone is being used. Example: "America/New_York".`);
  buildCalendar();
  if (DEV.onBoot) DEV.onBoot({ rebuild: buildCalendar, message: showMessage, prefix: PREFIX });
  const today = todayNum();
  if (today < doorDate(1)) $("subtitle").textContent = "The first door opens Dec 1. Almost time! ❄️";
  // Unlock at midnight without a reload; rebuild only when the day changes.
  let lastDay = today;
  setInterval(() => {
    const now = todayNum();
    if (now !== lastDay) { lastDay = now; buildCalendar(); }
  }, 30000);
}
