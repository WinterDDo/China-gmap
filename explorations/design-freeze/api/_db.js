// One database for the visit counts; DATABASE_URL comes from the Neon integration in the Vercel project.
const { neon } = require("@neondatabase/serverless");
const { SCHEMA } = require("./_visit");
let sql = null, ready = null;
function db() {
  const url = process.env.DATABASE_URL || process.env.POSTGRES_URL;
  if (!url) throw new Error("no DATABASE_URL: connect a Neon database to the Vercel project");
  if (!sql) sql = neon(url);
  if (!ready) ready = sql.query(SCHEMA).then(() => sql.query("CREATE INDEX IF NOT EXISTS visits_day ON visits (day)"))
    .catch((e) => { ready = null; throw e; });
  return ready.then(() => sql);
}
module.exports = { db };
