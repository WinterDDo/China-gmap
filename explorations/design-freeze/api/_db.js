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
    // ALTER locks the table even when the column is there, so look first and alter only what is missing
    .then(() => sql.query("SELECT column_name FROM information_schema.columns WHERE table_name = 'visits'"))
    .then((cols) => { const have = new Set(cols.map((c) => c.column_name));
      return MIGRATE.filter(([c]) => !have.has(c)).reduce((p, [, q]) => p.then(() => sql.query(q).catch(ok)), Promise.resolve()); });
  return ready.then(() => sql);
}
module.exports = { db };
