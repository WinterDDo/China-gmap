// GET /api/stats?days=7 with "Authorization: Bearer <STATS_KEY>": totals for stats.html. Sums only; no row leaves.
const crypto = require("crypto");
const { STEPS, KEEP_DAYS, TODAY } = require("./_visit");
const { db } = require("./_db");

const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && crypto.timingSafeEqual(x, y); };
const DEEP = ["archive", "pk", "guess", "cards", "person", "story", "stamp", "home"];

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("X-Robots-Tag", "noindex");
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  const key = process.env.STATS_KEY || "";
  const got = String(req.headers.authorization || "").replace(/^Bearer\s+/i, "");
  if (key.length < 8) { res.statusCode = 503; return res.end(JSON.stringify({ error: "no_key" })); }
  if (!same(got, key)) { res.statusCode = 401; return res.end(JSON.stringify({ error: "wrong_key" })); }
  const days = Math.max(1, Math.min(KEEP_DAYS, parseInt((req.query && req.query.days) || "7", 10) || 7));
  const since = `day > ${TODAY} - ${days}`;
  try {
    const sql = await db();
    const q = (t) => sql.query(t);
    await q(`DELETE FROM visits WHERE day < ${TODAY} - ${KEEP_DAYS}`);       // also here, in case no visitor comes for a while
    const [daily, pages, refs, hosts, countries, devs, langs, steps, funnel] = await Promise.all([
      q(`SELECT day::text AS k, count(*)::int AS n, count(*) FILTER (WHERE ref <> 'internal')::int AS entries FROM visits WHERE ${since} GROUP BY 1 ORDER BY 1`),
      q(`SELECT page AS k, count(*)::int AS n FROM visits WHERE ${since} AND ref <> 'internal' GROUP BY 1 ORDER BY 2 DESC`),
      q(`SELECT ref AS k, count(*)::int AS n FROM visits WHERE ${since} AND ref <> 'internal' GROUP BY 1 ORDER BY 2 DESC`),
      q(`SELECT host AS k, count(*)::int AS n FROM visits WHERE ${since} AND host <> '' GROUP BY 1 ORDER BY 2 DESC LIMIT 10`),
      q(`SELECT country AS k, count(*)::int AS n FROM visits WHERE ${since} AND ref <> 'internal' GROUP BY 1 ORDER BY 2 DESC LIMIT 10`),
      q(`SELECT dev AS k, count(*)::int AS n FROM visits WHERE ${since} AND ref <> 'internal' GROUP BY 1 ORDER BY 2 DESC`),
      q(`SELECT lang AS k, count(*)::int AS n FROM visits WHERE ${since} AND ref <> 'internal' GROUP BY 1 ORDER BY 2 DESC`),
      q(`SELECT s AS k, count(*)::int AS n FROM visits, unnest(steps) s WHERE ${since} GROUP BY 1 ORDER BY 2 DESC`),
      q(`SELECT page AS k, count(*)::int AS landed,
           count(*) FILTER (WHERE 'city' = ANY(steps))::int AS opened,
           count(*) FILTER (WHERE steps && ARRAY[${DEEP.map((s) => `'${s}'`).join(",")}])::int AS deeper,
           count(*) FILTER (WHERE 'share' = ANY(steps))::int AS shared
         FROM visits WHERE ${since} AND ref <> 'internal' GROUP BY 1 ORDER BY 2 DESC`),
    ]);
    res.statusCode = 200;
    res.end(JSON.stringify({ days, steps_known: STEPS, daily, pages, refs, hosts, countries, devs, langs, steps, funnel }));
  } catch (e) {
    console.error("stats failed:", e && e.message);
    res.statusCode = 500;
    res.end(JSON.stringify({ error: "db" }));
  }
};
