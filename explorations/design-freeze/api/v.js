// POST /api/v: one visit record from the page (see _visit.js). Always answers 204 so the visitor never sees an error;
// what went wrong goes to the function log. sendBeacon sends text/plain, which Vercel hands over as a string.
const { clean, UPSERT, KEEP_DAYS, DAILY_CAP, TODAY } = require("./_visit");
const { db } = require("./_db");

let today = { day: "", n: 0, at: 0 };   // per warm instance: how many rows today, re-read at most once a minute

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") { res.statusCode = 405; return res.end(); }
  let body = null;
  try { body = req.body; } catch (e) { body = null; }          // a malformed JSON body throws in Vercel's getter
  if (Buffer.isBuffer(body)) body = body.toString("utf8");
  const row = body == null ? null : clean(body, req.headers);
  if (row) {
    try {
      const sql = await db();
      if (Date.now() - today.at > 60000) {
        const r = await sql.query(`SELECT ${TODAY}::text AS day, count(*)::int AS n FROM visits WHERE day = ${TODAY}`);
        today = { day: r[0].day, n: r[0].n, at: Date.now() };
        if (Math.random() < 0.05) await sql.query(`DELETE FROM visits WHERE day < ${TODAY} - ${KEEP_DAYS}`);
      }
      if (today.n < DAILY_CAP) {
        await sql.query(UPSERT, [row.id, row.page, row.lang, row.ref, row.host, row.dev, row.country, row.steps, row.seq, row.secs, row.items, row.ret]);
        today.n += 1;
      } else console.error("visit not saved: daily cap reached", today.day);
    } catch (e) {
      console.error("visit not saved:", e && e.message);
    }
  }
  res.statusCode = 204;
  res.end();
};
