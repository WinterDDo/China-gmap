// Our own visit counts (docs/plans/2026-12-05-own-analytics.md). One row per page load; the id lives only in the
// page's memory, so nobody can be recognised across visits. No IP and no full referrer address is stored.
//
//   browser (chinamap.app only) --sendBeacon--> /api/v --clean()--> visits (Neon Postgres) <--/api/stats (owner's GitHub sign-in, _auth.js)-- stats.html
//
// clean() is the only gate: anything that is not exactly the shape below is dropped whole.
const PAGES = ["home", "city", "province", "cities", "about", "world", "other"];
const REFS = ["direct", "internal", "search", "social", "other"];
const STEPS = ["city", "archive", "pk", "guess", "cards", "stamp", "home", "share", "person", "story", "map", "seal", "vote"];
// how many days since this browser first came (owner, 2026-12-08): d1 = the first day, d7 = days 2–7, d30 = 8–30, d30p = later.
// Four buckets only, never a date or an id. The page keeps nothing for it in a European time zone; the server also
// blanks it for visits from the EEA, the UK and Switzerland, so a traveller's browser is not counted there either.
const RETS = ["d1", "d7", "d30", "d30p"];
const NO_RET = /^(AT|BE|BG|HR|CY|CZ|DK|EE|FI|FR|DE|GR|HU|IE|IT|LV|LT|LU|MT|NL|PL|PT|RO|SK|SI|ES|SE|IS|LI|NO|GB|CH|RE|GP|MQ|GF|YT|MF|BL|AX|GI|IM|JE|GG|FO)$/;
const BOT = /bot|crawl|spider|slurp|headless|lighthouse|preview|facebookexternalhit|embedly|python|curl|wget|phantom|puppeteer|playwright/i;
const MAX_BODY = 2048;
const ITEM = /^(c:\d{6}|v:\d{2}|p:\d{1,8}|n:[A-Z]{2})$/;   // a city's code, a province's code, a person's CBDB id, a vote for the next country (world preview)
const KEEP_DAYS = 395;
const DAILY_CAP = 20000;   // more new rows than this in one day is an attack, not visitors: stop writing (counts stay true up to it)

const str = (v, n) => (typeof v === "string" ? v.slice(0, n) : "");

function clean(body, headers) {
  if (typeof body === "string") {
    if (body.length > MAX_BODY) return null;
    try { body = JSON.parse(body); } catch (e) { return null; }
  }
  if (!body || typeof body !== "object" || Array.isArray(body) || body.v !== 1) return null;
  const ua = String(headers["user-agent"] || "");
  if (!ua || BOT.test(ua)) return null;
  const origin = String(headers.origin || headers.referer || "");
  if (origin && !/^https:\/\/(www\.)?chinamap\.app(\/|$)/.test(origin)) return null;
  if (typeof body.id !== "string" || !/^[a-z0-9]{8,24}$/.test(body.id)) return null;
  if (!PAGES.includes(body.page) || !REFS.includes(body.ref)) return null;
  const steps = Array.isArray(body.steps) ? body.steps : [];
  if (steps.length > STEPS.length || !steps.every((s) => STEPS.includes(s))) return null;
  const host = body.ref === "internal" || body.ref === "direct" ? "" : str(body.host, 80).toLowerCase();
  if (host && !/^[a-z0-9.-]+$/.test(host)) return null;
  const country = String(headers["x-vercel-ip-country"] || "").toUpperCase();
  const items = body.items === undefined ? [] : body.items;
  if (!Array.isArray(items) || items.length > 30 || !items.every((t) => typeof t === "string" && ITEM.test(t))) return null;
  if (body.ret !== undefined && body.ret !== "" && !RETS.includes(body.ret)) return null;
  return {
    id: body.id,
    page: body.page,
    lang: body.page === "about" ? "" : body.lang === "en" ? "en" : body.lang === "zh" ? "zh" : "",   // the about page holds both languages
    ref: body.ref,
    host,
    dev: body.dev === "m" ? "m" : body.dev === "d" ? "d" : "",
    country: /^[A-Z]{2}$/.test(country) ? country : "",
    steps: [...new Set(steps)].sort(),
    seq: [...new Set(steps)],                       // the order things were first done in this page load
    items,                                          // which city / province / person was opened (owner, 2026-12-05)
    // seconds the page was actually on screen; null when the page did not say (pages cached from before 2026-12-05)
    secs: Number.isInteger(body.secs) && body.secs >= 0 ? Math.min(body.secs, 3600) : null,
    ret: RETS.includes(body.ret) && !NO_RET.test(country) ? body.ret : "",   // "" = not said (Europe, older pages)
  };
}

const SCHEMA = `CREATE TABLE IF NOT EXISTS visits (
  id text PRIMARY KEY, day date NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Shanghai')::date,
  page text NOT NULL, lang text NOT NULL, ref text NOT NULL, host text NOT NULL,
  dev text NOT NULL, country text NOT NULL, steps text[] NOT NULL, first_seen timestamptz NOT NULL DEFAULT date_trunc('hour', now()),
  last_seen timestamptz NOT NULL DEFAULT date_trunc('hour', now()))`;   // times to the hour only
// added 2026-12-05 for paths and engaged time (dashboard v2). Rows from before have an empty seq (the dashboard falls
// back to steps, order unknown) and secs NULL (time unknown, left out of every time figure).
const MIGRATE = [
  ["seq", "ALTER TABLE visits ADD COLUMN IF NOT EXISTS seq text[] NOT NULL DEFAULT '{}'"],
  ["secs", "ALTER TABLE visits ADD COLUMN IF NOT EXISTS secs int"],
  ["items", "ALTER TABLE visits ADD COLUMN IF NOT EXISTS items text[] NOT NULL DEFAULT '{}'"],
  ["ret", "ALTER TABLE visits ADD COLUMN IF NOT EXISTS ret text NOT NULL DEFAULT ''"],   // 2026-12-08
];

// steps only ever grow: a later beacon from the same page load adds what was done since
// the page sends its whole sequence and its whole on-screen time each time, so the longer and the larger win
const UPSERT = `INSERT INTO visits (id, page, lang, ref, host, dev, country, steps, seq, secs, items, ret) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
  ON CONFLICT (id) DO UPDATE SET steps = ARRAY(SELECT DISTINCT unnest(visits.steps || EXCLUDED.steps) ORDER BY 1),
  seq = CASE WHEN cardinality(EXCLUDED.seq) > cardinality(visits.seq) THEN EXCLUDED.seq ELSE visits.seq END,
  secs = GREATEST(visits.secs, EXCLUDED.secs),
  items = (SELECT coalesce(array_agg(x), '{}') FROM (SELECT DISTINCT unnest(visits.items || EXCLUDED.items) AS x LIMIT 30) t),
  lang = CASE WHEN EXCLUDED.lang <> '' THEN EXCLUDED.lang ELSE visits.lang END, ret = CASE WHEN visits.ret = '' THEN EXCLUDED.ret ELSE visits.ret END, last_seen = date_trunc('hour', now())
  WHERE visits.last_seen > now() - interval '2 days'`;
const TODAY = "(now() AT TIME ZONE 'Asia/Shanghai')::date";

module.exports = { clean, PAGES, REFS, STEPS, RETS, SCHEMA, MIGRATE, UPSERT, KEEP_DAYS, MAX_BODY, DAILY_CAP, TODAY };
