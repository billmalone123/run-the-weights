// Vercel serverless function: Labs analytics counts (flag analytics_debug, off for everyone).
// POST { event } with event one of open, done, share, swap. Labs passcode required (404 without it).
// Needs DATABASE_URL only; without it answers 503 { error: 'off' }. Any failure answers 500 { error: 'server' }.
// It never reads or stores the IP address, a name or any workout data.
'use strict';
var labsAllowed = require('./labs.js').labsAllowed;
var C = require('./_count.js');
var counter = null;
async function handler(req, res, make) {
  res.setHeader('Cache-Control', 'no-store');
  try {
    if (req.method !== 'POST' || !labsAllowed(req)) { res.status(404).json({ error: 'Not found' }); return; }
    if (!make && !(process.env.DATABASE_URL || '').trim()) { res.status(503).json({ error: 'off' }); return; }
    var b = req.body;
    if (typeof b === 'string') { try { b = JSON.parse(b); } catch (e) { b = null; } }
    if (!b || typeof b !== 'object') { res.status(400).json({ error: 'bad_request' }); return; }
    var c = make ? make() : (counter || (counter = C.createCounter({ db: C.neonCounts(process.env.DATABASE_URL) })));
    var r = await c.record(String(b.event || ''));
    res.status(r[0]).json(r[1]);
  } catch (e) {
    res.status(500).json({ error: 'server' });
  }
}
module.exports = function(req, res) { return handler(req, res); };
module.exports.handler = handler;
