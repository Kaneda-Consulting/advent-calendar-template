/**
 * Lead Advent Calendar: feedback collector (optional; only for syncing across devices).
 *
 * Append-only. Each valid POST adds one row to the "Feedback" tab. It never reads rows back and
 * never returns sheet data, only {"ok":true} or {"ok":false}.
 * Setup steps: docs/google-sheets-sync.md
 *
 * @OnlyCurrentDoc
 */

// ---- Settings. STATUSES and CHANNELS must match site/config.js exactly. -------------------------
var SHEET_NAME = 'Feedback';
var LATEST_NAME = 'Latest';
var HEADERS = ['timestamp', 'day', 'lead_id', 'rating', 'why', 'status', 'channel'];
var STATUSES = ['Not yet', 'Drafted', 'Sent', 'Replied', 'Meeting booked', 'Not a fit'];
var CHANNELS = ['None yet', 'Email', 'Phone', 'LinkedIn', 'Contact form', 'In person', 'Other'];
var WHY_MAX = 2000;
var BODY_MAX = 10000;         // reject bigger payloads outright
var RATE_MAX = 30;            // submissions allowed in total...
var RATE_WINDOW_SEC = 60;     // ...per this many seconds
var LEAD_ID_PATTERN = /^[A-Za-z0-9_.-]{1,100}$/;

// ---- Entry point ----------------------------------------------------------------------------------
function doPost(e) {
  try {
    var raw = e && e.postData && e.postData.contents;
    if (typeof raw !== 'string' || raw.length === 0 || raw.length > BODY_MAX) return reply_(false);

    var data;
    try { data = JSON.parse(raw); } catch (err) { return reply_(false); }

    // Shared secret: the "secret" Script Property must equal FEEDBACK_SECRET in site/config.js.
    // The secret is visible in the public page, so this only blocks drive-by spam.
    var expected = PropertiesService.getScriptProperties().getProperty('secret');
    if (!expected || !data || data.secret !== expected) return reply_(false);

    var row = validate_(data);
    if (!row) return reply_(false);

    var lock = LockService.getScriptLock();
    lock.waitLock(10000);
    try {
      if (!rateOk_()) return reply_(false);
      sheet_().appendRow([
        new Date(),                 // server time; the client's clock isn't trusted
        row.day,
        safe_(row.lead_id),
        row.rating,
        safe_(row.why),
        row.status,
        row.channel
      ]);
    } finally {
      lock.releaseLock();
    }
    return reply_(true);
  } catch (err) {
    return reply_(false);
  }
}

// ---- Validation: returns a clean row, or null. Unknown fields are ignored. ------------------------
function validate_(d) {
  if (!d || typeof d !== 'object' || Array.isArray(d)) return null;
  if (!isInt_(d.day) || d.day < 1 || d.day > 25) return null;
  if (!isInt_(d.rating) || d.rating < 1 || d.rating > 5) return null;
  if (typeof d.lead_id !== 'string' || !LEAD_ID_PATTERN.test(d.lead_id)) return null;
  if (STATUSES.indexOf(d.status) === -1) return null;
  if (CHANNELS.indexOf(d.channel) === -1) return null;
  var why = d.why === undefined || d.why === null ? '' : d.why;
  if (typeof why !== 'string' || why.length > WHY_MAX) return null;
  return { day: d.day, lead_id: d.lead_id, rating: d.rating, why: why, status: d.status, channel: d.channel };
}

function isInt_(n) {
  return typeof n === 'number' && isFinite(n) && Math.floor(n) === n;
}

// Stop spreadsheet formulas: a leading = + - @ (or tab / carriage return) gets a ' in front.
function safe_(v) {
  var s = String(v);
  return /^[=+\-@\t\r]/.test(s) ? "'" + s : s;
}

// At most RATE_MAX accepted submissions per window. Called while holding the script lock.
function rateOk_() {
  var cache = CacheService.getScriptCache();
  var n = Number(cache.get('rl')) || 0;
  if (n >= RATE_MAX) return false;
  cache.put('rl', String(n + 1), RATE_WINDOW_SEC);
  return true;
}

function sheet_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  return ss.getSheetByName(SHEET_NAME) || createFeedbackSheet_(ss);
}

function reply_(ok) {
  return ContentService.createTextOutput(JSON.stringify({ ok: ok }))
    .setMimeType(ContentService.MimeType.JSON);
}

// ---- One-time setup. Run from the editor (see docs/google-sheets-sync.md), not by the web app. ----
function setup() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss.getSheetByName(SHEET_NAME)) createFeedbackSheet_(ss);

  var latest = ss.getSheetByName(LATEST_NAME) || ss.insertSheet(LATEST_NAME);
  latest.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]).setFontWeight('bold');
  latest.setFrozenRows(1);
  // The formula returns timestamps as raw numbers, so give the column a date format.
  latest.getRange('A2:A').setNumberFormat('yyyy-mm-dd hh:mm:ss');
  // Newest row per lead_id (column 3). Verify it in the Sheet after the first test submission.
  latest.getRange('A2').setFormula(
    '=IFERROR(SORTN(SORT(FILTER(Feedback!A2:G,Feedback!A2:A<>""),1,FALSE),9^9,2,3,TRUE),"No feedback yet")'
  );
}

function createFeedbackSheet_(ss) {
  var sh = ss.insertSheet(SHEET_NAME, 0);
  sh.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]).setFontWeight('bold');
  sh.setFrozenRows(1);
  return sh;
}
