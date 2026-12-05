// The owner's sign-in for the dashboard (2026-12-05): "Sign in with GitHub", and only one GitHub account gets in.
//
//   stats.html --> /api/auth/login --> github.com (owner approves) --> /api/auth/callback --> session cookie --> /api/stats
//
// The session is a signed cookie (HMAC-SHA256), readable only by the server (HttpOnly), sent only to /api, 30 days.
// The signing key mixes GITHUB_CLIENT_SECRET (random, from GitHub) with STATS_KEY, so changing either signs everyone out.
// GitHub's access token is used once to ask "who is this" and never stored.
const crypto = require("crypto");

const OWNER_ID = 36722505;                 // github.com/WinterDDo; the numeric id survives a change of login name
const COOKIE = "js_s";
const STATE = "js_state";
const DAYS = 30;

function secret() {
  const a = process.env.GITHUB_CLIENT_SECRET || "", b = process.env.STATS_KEY || "";
  if (a.length < 20 || b.length < 8) return null;
  return a + "|" + b;
}
const b64 = (s) => Buffer.from(s).toString("base64url");
const sign = (data, key) => crypto.createHmac("sha256", key).update(data).digest("base64url");
const same = (x, y) => { const a = Buffer.from(String(x)), b = Buffer.from(String(y)); return a.length === b.length && crypto.timingSafeEqual(a, b); };

function cookies(req) {
  const out = {};
  String(req.headers.cookie || "").split(";").forEach((p) => {
    const i = p.indexOf("="); if (i <= 0) return;
    try { out[p.slice(0, i).trim()] = decodeURIComponent(p.slice(i + 1).trim()); } catch (e) { /* a malformed cookie is no cookie */ }
  });
  return out;
}
function setCookie(res, name, value, maxAge) {
  const prev = res.getHeader("Set-Cookie"), list = prev ? [].concat(prev) : [];
  list.push(`${name}=${encodeURIComponent(value)}; Path=/api; Max-Age=${maxAge}; HttpOnly; Secure; SameSite=Lax`);
  res.setHeader("Set-Cookie", list);
}

function issue(res, user) {
  const key = secret(); if (!key) throw new Error("sign-in is not set up");
  const data = b64(JSON.stringify({ id: user.id, login: user.login, exp: Math.floor(Date.now() / 1000) + DAYS * 86400 }));
  setCookie(res, COOKIE, data + "." + sign(data, key), DAYS * 86400);
}

// who is signed in, or null
function who(req) {
  const key = secret(), c = cookies(req)[COOKIE];
  if (!key || !c || c.indexOf(".") < 0) return null;
  const [data, mac] = c.split(".");
  if (!same(mac, sign(data, key))) return null;
  try {
    const p = JSON.parse(Buffer.from(data, "base64url").toString("utf8"));
    return p.id === OWNER_ID && p.exp > Date.now() / 1000 ? p : null;
  } catch (e) { return null; }
}

module.exports = { OWNER_ID, COOKIE, STATE, secret, cookies, setCookie, issue, who, same };
