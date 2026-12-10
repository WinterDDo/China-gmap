// GET /api/stats?days=7: grouped counts for stats.html, this period and the one before it, so the page can slice,
// filter and compare without asking again. Only the owner's GitHub sign-in gets an answer (_auth.js).
// Groups only, never a row or an id: every line is "this many page loads looked like this".
const { KEEP_DAYS, TODAY } = require("./_visit");
const { who } = require("./_auth");
const { db } = require("./_db");

const COLS = ["cur", "day", "page", "ref", "host", "country", "dev", "lang", "seq", "tb", "ret", "bot", "n", "secs"];
const MAX = 50000;   // groups; past this the answer says "truncated" and the page says so
const ICOLS = ["cur", "page", "ref", "country", "dev", "lang", "bot", "item", "n"];   // what was opened, grouped the same way
// on-screen time buckets (seconds): -1 = unknown (older pages), 0 = under 10, 1 = 10–30, 2 = 30–60, 3 = 1–3 min, 4 = 3–10 min, 5 = over 10 min
// likely robot (2026-12-10): a computer opening one city page straight, on screen 1 second or less, doing nothing.
// 76 of 115 rows on 12-05..12-10 looked like this (residential IPs in South America, in batches on the hour); real
// visits that land on a city page stay 2 seconds or more. Only a label: the rows stay, the page hides them by default.
const BOT = "(dev = 'd' AND ref = 'direct' AND page = 'city' AND secs IS NOT NULL AND secs <= 1 AND cardinality(seq) = 0 AND cardinality(steps) = 0)";
const TB = "CASE WHEN secs IS NULL THEN -1 WHEN secs < 10 THEN 0 WHEN secs < 30 THEN 1 WHEN secs < 60 THEN 2 WHEN secs < 180 THEN 3 WHEN secs < 600 THEN 4 ELSE 5 END";

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("X-Robots-Tag", "noindex");
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  let me = null;
  try { me = who(req); } catch (e) { me = null; }
  if (!me) { res.statusCode = 401; return res.end(JSON.stringify({ error: "signin" })); }
  const days = Math.max(1, Math.min(180, parseInt((req.query && req.query.days) || "7", 10) || 7));
  try {
    const sql = await db();
    await sql.query(`DELETE FROM visits WHERE day < ${TODAY} - ${KEEP_DAYS}`);
    const rows = await sql.query(
      `SELECT (day > ${TODAY} - ${days}) AS cur, day::text AS day, page, ref,
              CASE WHEN day > ${TODAY} - ${days} THEN host ELSE '' END AS host, country, dev, lang,
              array_to_string(CASE WHEN cardinality(seq) = 0 THEN steps ELSE seq END, '>') AS seq,
              ${TB} AS tb, ret, ${BOT} AS bot, count(*)::int AS n, coalesce(sum(secs), 0)::int AS secs
         FROM visits WHERE day > ${TODAY} - ${2 * days}
        GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 ORDER BY 1 DESC, 13 DESC LIMIT ${MAX + 1}`);
    // what was opened, by the same slices the page filters on (no host, no day: kept small)
    const items = await sql.query(
      `SELECT (day > ${TODAY} - ${days}) AS cur, page, ref, country, dev, lang, ${BOT} AS bot, unnest(items) AS item, count(*)::int AS n
         FROM visits WHERE day > ${TODAY} - ${2 * days} AND cardinality(items) > 0
        GROUP BY 1, 2, 3, 4, 5, 6, 7, 8 ORDER BY 9 DESC LIMIT ${MAX + 1}`);
    res.statusCode = 200;
    res.end(JSON.stringify({ days, login: me.login, cols: COLS, truncated: rows.length > MAX, rows: rows.slice(0, MAX).map((r) => COLS.map((c) => r[c])),
      icols: ICOLS, itemsTruncated: items.length > MAX, items: items.slice(0, MAX).map((r) => ICOLS.map((c) => r[c])) }));
  } catch (e) {
    console.error("stats failed:", e && e.message);
    res.statusCode = 500;
    res.end(JSON.stringify({ error: "db" }));
  }
};
