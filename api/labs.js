// Vercel serverless function: the Labs unlock check (8.63).
// The passcode is compared here against the LABS_SECRET env var set in the
// Vercel project. It is never in index.html (this repo is public).
//
// POST with header x-labs-secret. 200 { ok: true } when it matches.
// Anything else, including a missing or wrong secret, a missing LABS_SECRET
// or another method, answers 404 so the endpoint gives nothing away.
// Every api/ endpoint a Labs feature uses must start with labsAllowed(req).
var crypto = require('crypto');

function labsAllowed(req) {
  var want = process.env.LABS_SECRET;
  var got = req && req.headers ? req.headers['x-labs-secret'] : null;
  if (typeof want !== 'string' || !want || typeof got !== 'string' || !got) return false;
  var a = crypto.createHash('sha256').update(want).digest();
  var b = crypto.createHash('sha256').update(got).digest();
  return crypto.timingSafeEqual(a, b);
}

module.exports = function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST' || !labsAllowed(req)) { res.status(404).json({ error: 'Not found' }); return; }
  res.status(200).json({ ok: true });
};
module.exports.labsAllowed = labsAllowed;
