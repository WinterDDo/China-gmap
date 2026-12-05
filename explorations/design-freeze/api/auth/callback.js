// GET /api/auth/callback?code=…&state=…: GitHub sends the owner back here. Check the state, ask GitHub who it is,
// let in only the owner's account, then back to the dashboard. Every failure lands on stats.html with a reason.
const { OWNER_ID, STATE, cookies, setCookie, issue, same } = require("../_auth");

const back = (res, e) => { res.statusCode = 302; res.setHeader("Location", "/stats.html" + (e ? "?e=" + e : "")); res.end(); };

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const q = req.query || {}, want = cookies(req)[STATE];
  setCookie(res, STATE, "", 0);
  if (!q.code || !q.state || !want || !same(q.state, want)) return back(res, "state");
  try {
    const t = await fetch("https://github.com/login/oauth/access_token", {
      method: "POST", headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify({ client_id: process.env.GITHUB_CLIENT_ID, client_secret: process.env.GITHUB_CLIENT_SECRET, code: String(q.code),
        redirect_uri: "https://www.chinamap.app/api/auth/callback" }),
    }).then((r) => r.json());
    if (!t.access_token) { console.error("sign-in: no token", t.error); return back(res, "github"); }
    const u = await fetch("https://api.github.com/user", { headers: { Authorization: "Bearer " + t.access_token, "User-Agent": "chinamap-stats", Accept: "application/vnd.github+json" } }).then((r) => r.json());
    if (u.id !== OWNER_ID) { console.error("sign-in refused for", u.login); return back(res, "notowner"); }
    issue(res, u);
    return back(res, "");
  } catch (e) {
    console.error("sign-in failed:", e && e.message);
    return back(res, "github");
  }
};
