// GET /api/auth/login: off to GitHub to sign in. A random state in a short cookie stops forged sign-ins (CSRF).
const crypto = require("crypto");
const { STATE, setCookie, secret } = require("../_auth");

module.exports = (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const id = process.env.GITHUB_CLIENT_ID;
  if (!id || !secret()) {   // client id, client secret and STATS_KEY are all needed to sign in
    res.statusCode = 302; res.setHeader("Location", "/stats.html?e=setup"); return res.end(); }
  const state = crypto.randomBytes(16).toString("hex");
  setCookie(res, STATE, state, 600);
  const q = new URLSearchParams({ client_id: id, redirect_uri: "https://www.chinamap.app/api/auth/callback", state, allow_signup: "false" });
  res.statusCode = 302;
  res.setHeader("Location", "https://github.com/login/oauth/authorize?" + q);
  res.end();
};
