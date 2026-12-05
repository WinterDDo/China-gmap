// One database for the visit counts; DATABASE_URL comes from the Neon integration in the Vercel project.
const { neon } = require("@neondatabase/serverless");
const { SCHEMA, MIGRATE } = require("./_visit");
let sql = null, ready = null;
function db() {
  const url = process.env.DATABASE_URL || process.env.POSTGRES_URL;
  if (!url) throw new Error("no DATABASE_URL: connect a Neon database to the Vercel project");
  if (!sql) sql = neon(url);
  // two cold starts creating the table at once: the loser's "already exists" is fine
  const ok = (e) => { if (e && (e.code === "42P07" || e.code === "23505")) return; ready = null; throw e; };
  if (!ready) ready = sql.query(SCHEMA).catch(ok).then(() => sql.query("CREATE INDEX IF NOT EXISTS visits_day ON visits (day)").catch(ok))
    .then(() => MIGRATE.reduce((p, q) => p.then(() => sql.query(q).catch(ok)), Promise.resolve()));
  return ready.then(() => sql);
}
module.exports = { db };
