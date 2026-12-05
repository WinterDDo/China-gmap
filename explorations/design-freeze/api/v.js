// POST /api/v: one visit record from the page (see _visit.js). Always answers 204 so the visitor never sees an error;
// what went wrong goes to the function log.
const { clean, UPSERT, KEEP_DAYS, MAX_BODY } = require("./_visit");
const { db } = require("./_db");

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") { res.statusCode = 405; return res.end(); }
  let body = req.body;
  if (body === undefined) {
    body = await new Promise((ok) => { let s = ""; req.on("data", (c) => { s += c; if (s.length > MAX_BODY) req.destroy(); }); req.on("end", () => ok(s)); req.on("error", () => ok("")); });
  }
  if (Buffer.isBuffer(body)) body = body.toString("utf8");
  const row = clean(body, req.headers);
  if (row) {
    try {
      const sql = await db();
      await sql.query(UPSERT, [row.id, row.page, row.lang, row.ref, row.host, row.utm, row.dev, row.country, row.steps]);
      if (Math.random() < 0.01) await sql.query(`DELETE FROM visits WHERE day < current_date - ${KEEP_DAYS}`);
    } catch (e) {
      console.error("visit not saved:", e && e.message);
    }
  }
  res.statusCode = 204;
  res.end();
};
