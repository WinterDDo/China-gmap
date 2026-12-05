// GET /api/auth/logout: forget the session cookie.
const { COOKIE, setCookie } = require("../_auth");
module.exports = (req, res) => { setCookie(res, COOKIE, "", 0); res.setHeader("Cache-Control", "no-store"); res.statusCode = 302; res.setHeader("Location", "/stats.html?e=out"); res.end(); };
