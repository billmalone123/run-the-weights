// Vercel serverless function: accounts and cloud backup (Labs flag accounts_backup, off for everyone).
// POST only, JSON { action, ... }. Like every Labs endpoint it answers 404 without the right x-labs-secret.
// If any of DATABASE_URL, SESSION_SECRET, APP_URL, GMAIL_USER, GMAIL_APP_PASSWORD or MAIL_FROM is missing it
// answers 503 { error: 'off' } and does nothing else. Any failure answers 500 { error: 'server' }; the app
// itself never depends on this endpoint. Bodies, codes and tokens are never logged.
'use strict';
var labsAllowed = require('./labs.js').labsAllowed;
var acct = require('./_acct.js');

var core = null;
function getCore() {
  if (!core) {
    var env = process.env;
    core = acct.createAccounts({ db: require('./_acct_db.js').neonDb(env.DATABASE_URL), mail: require('./_mail.js').gmailMail(env), env: env });
  }
  return core;
}
function clientIp(req) {
  var f = req.headers && req.headers['x-forwarded-for'];
  return String(f || (req.socket && req.socket.remoteAddress) || '').split(',')[0].trim();
}
async function handler(req, res, make) {
  res.setHeader('Cache-Control', 'no-store');
  try {
    if (req.method !== 'POST' || !labsAllowed(req)) { res.status(404).json({ error: 'Not found' }); return; }
    if (acct.missingEnv(process.env).length) { res.status(503).json({ error: 'off' }); return; }
    var b = req.body;
    if (typeof b === 'string') { try { b = JSON.parse(b); } catch (e) { b = null; } }
    if (!b || typeof b !== 'object') { res.status(400).json({ error: 'bad_request' }); return; }
    var r = await (make || getCore)().handle(String(b.action || ''), b, { ip: clientIp(req), session: req.headers['x-session'] });
    res.status(r[0]).json(r[1]);
  } catch (e) {
    res.status(500).json({ error: 'server' });
  }
}
module.exports = function(req, res) { return handler(req, res); };
module.exports.handler = handler;
