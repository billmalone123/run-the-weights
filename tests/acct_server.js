// Test server for browser tests of accounts and backup: serves the app and runs the real api/account.js and
// api/labs.js with the fake database and mail from tests/acct_fakes.js. No network, no real keys.
// node tests/acct_server.js <port> [--noenv]. Test only hooks under /__test/: mail (last code and link), state,
// clock (move time forward), down (database down on or off), counts (Labs counts with the raw bodies sent).
'use strict';
var http = require('http'), fs = require('fs'), path = require('path');
var C = require('../api/_count.js'), countRoute = require('../api/count.js'), counts = {}, countBodies = [];
var F = require('./acct_fakes.js'), acct = require('../api/_acct.js'), route = require('../api/account.js'), labs = require('../api/labs.js');
var port = +process.argv[2] || 8810, noenv = process.argv.indexOf('--noenv') !== -1, root = path.join(__dirname, '..');
process.env.LABS_SECRET = 'test-only-pass';
acct.NEED_ENV.forEach(function(k) { if (noenv) delete process.env[k]; else process.env[k] = F.TEST_ENV[k]; });
var db = F.fakeDb(), mail = F.fakeMail(), skew = 0;
var core = acct.createAccounts({ db: db, mail: mail, env: F.TEST_ENV, now: function() { return Date.now() + skew; } });
var TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json' };
function wrap(res) {
  return { setHeader: function(k, v) { res.setHeader(k, v); }, status: function(c) { res.statusCode = c; return this; },
    json: function(j) { res.setHeader('Content-Type', 'application/json'); res.end(JSON.stringify(j)); } };
}
http.createServer(function(req, res) {
  var u = req.url.split('?')[0], chunks = [];
  req.on('data', function(c) { chunks.push(c); });
  req.on('end', function() {
    var raw = Buffer.concat(chunks).toString('utf8'), body = null;
    try { body = raw ? JSON.parse(raw) : {}; } catch (e) { body = raw; }
    var r = { method: req.method, headers: req.headers, body: body, socket: req.socket };
    if (u === '/api/account') return route.handler(r, wrap(res), function() { return core; });
    if (u === '/api/labs') return labs(r, wrap(res));
    if (u === '/api/count') { countBodies.push(raw); return countRoute.handler(r, wrap(res), function() { return C.createCounter({ db: { bump: async function(d, e) { counts[e] = (counts[e] || 0) + 1; } } }); }); }
    if (u === '/__test/counts') return wrap(res).status(200).json({ counts: counts, bodies: countBodies });
    if (u === '/__test/mail') { var last = mail.sent[mail.sent.length - 1]; return wrap(res).status(200).json(last ? Object.assign({ to: last.to, count: mail.sent.length }, F.parseMail(last)) : { count: 0 }); }
    if (u === '/__test/state') return wrap(res).status(200).json({ users: db._d.users.length, sessions: db._d.sessions.length, snaps: db._d.snaps.map(function(s) { return { kind: s.kind, version: s.version, counts: s.counts }; }) });
    if (u === '/__test/clock') { skew += +(body && body.ms) || 0; return wrap(res).status(200).json({ skew: skew }); }
    if (u === '/__test/down') { db._d.down = !!(body && body.down); return wrap(res).status(200).json({ down: db._d.down }); }
    var f = path.join(root, decodeURIComponent(u === '/' ? '/index.html' : u));
    if (f.indexOf(root) !== 0) { res.statusCode = 403; return res.end(); }
    fs.readFile(f, function(err, data) {
      if (err) { res.statusCode = 404; return res.end('not found'); }
      res.setHeader('Content-Type', TYPES[path.extname(f)] || 'application/octet-stream');
      res.end(data);
    });
  });
}).listen(port, function() { console.log('acct test server on ' + port + (noenv ? ' (no env)' : '')); });
