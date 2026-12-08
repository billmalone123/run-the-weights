// node count.js: Labs analytics counts with a fake database. Only day, event and a number are ever stored.
'use strict';
var C = require('./api/_count.js'), route = require('./api/count.js');
var pass = 0, fail = 0;
function ok(n, c) { if (c) pass++; else { fail++; console.log('FAIL ' + n); } }
function fake() { var rows = {}, f = { rows: rows, down: false, bump: async function(day, ev) { if (f.down) throw new Error('down'); var k = day + '|' + ev; rows[k] = (rows[k] || 0) + 1; } }; return f; }
function res() { var r = { h: {} }; return { r: r, setHeader: function(k, v) { r.h[k] = v; }, status: function(c) { r.c = c; return this; }, json: function(j) { r.j = j; } }; }
(async function() {
  var db = fake(), t = Date.UTC(2026, 11, 7, 23, 59), c = C.createCounter({ db: db, now: function() { return t; } });
  for (var i = 0; i < C.EVENTS.length; i++) ok(C.EVENTS[i] + ' is counted', (await c.record(C.EVENTS[i]))[0] === 200);
  await c.record('swap');
  ok('counts add up by day and event', db.rows['2026-12-07|swap'] === 2 && db.rows['2026-12-07|open'] === 1);
  t += 2 * 60 * 1000;
  await c.record('open');
  ok('a new day starts a new count', db.rows['2026-12-08|open'] === 1);
  ok('anything else is refused and not stored', (await c.record('name:Bill'))[0] === 400 && Object.keys(db.rows).length === 5);
  ok('only day, event and a number are stored', Object.keys(db.rows).every(function(k) { return /^\d{4}-\d{2}-\d{2}\|(open|done|share|swap)$/.test(k) && typeof db.rows[k] === 'number'; }));
  var saved = { L: process.env.LABS_SECRET, D: process.env.DATABASE_URL };
  process.env.LABS_SECRET = 'test-only-pass';
  var x = res(); await route.handler({ method: 'POST', headers: {}, body: { event: 'open' } }, x);
  ok('no Labs passcode: 404', x.r.c === 404);
  delete process.env.DATABASE_URL;
  x = res(); await route.handler({ method: 'POST', headers: { 'x-labs-secret': 'test-only-pass' }, body: { event: 'open' } }, x);
  ok('no DATABASE_URL: 503 off', x.r.c === 503 && x.r.j.error === 'off');
  var f2 = fake();
  x = res(); await route.handler({ method: 'POST', headers: { 'x-labs-secret': 'test-only-pass', 'x-forwarded-for': '9.8.7.6' }, body: { event: 'done', name: 'Someone', sets: 9 } }, x, function() { return C.createCounter({ db: f2 }); });
  ok('extra fields and the IP are ignored, only the event is counted', x.r.c === 200 && JSON.stringify(f2.rows).indexOf('9.8.7.6') === -1 && JSON.stringify(f2.rows).indexOf('Someone') === -1 && Object.keys(f2.rows).length === 1);
  f2.down = true;
  x = res(); await route.handler({ method: 'POST', headers: { 'x-labs-secret': 'test-only-pass' }, body: { event: 'done' } }, x, function() { return C.createCounter({ db: f2 }); });
  ok('database down: 500 with no detail', x.r.c === 500 && JSON.stringify(x.r.j) === '{"error":"server"}');
  ok('never cached', x.r.h['Cache-Control'] === 'no-store');
  ok('DOWN drops only the table UP makes', C.DOWN.length === 1 && C.DOWN[0] === 'DROP TABLE IF EXISTS rtw_counts' && /rtw_counts/.test(C.UP[0]));
  if (saved.L === undefined) delete process.env.LABS_SECRET; else process.env.LABS_SECRET = saved.L;
  if (saved.D === undefined) delete process.env.DATABASE_URL; else process.env.DATABASE_URL = saved.D;
  console.log(pass + ' passed, ' + fail + ' failed');
  process.exitCode = fail ? 1 : 0;
})().catch(function(e) { console.log('CRASH ' + e.stack); process.exitCode = 1; });
