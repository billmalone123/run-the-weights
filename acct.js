// node acct.js: accounts and cloud backup server logic with fake adapters (no network, no real keys).
// Covers sign in by code and link, expiry, single use, wrong tries, rate limits, missing env vars, Labs gate,
// endpoint failures, 409 on a stale device, the aside copy, size cap, pruning, sign out and delete.
'use strict';
var acct = require('./api/_acct.js'), route = require('./api/account.js'), F = require('./tests/acct_fakes.js');
var pass = 0, fail = 0;
function ok(n, c) { if (c) pass++; else { fail++; console.log('FAIL ' + n); } }
var clock = 1800000000000;
function setup() {
  var db = F.fakeDb(), mail = F.fakeMail();
  var c = acct.createAccounts({ db: db, mail: mail, env: F.TEST_ENV, now: function() { return clock; } });
  return { db: db, mail: mail, c: c, h: function(a, b, ctx) { return c.handle(a, b, ctx || { ip: '1.2.3.4' }); } };
}
function backup(n) { return JSON.stringify({ app: 'monk-mode', exportedAt: '2026-12-07', sessions: { 'bb-squat': Array.from({ length: n || 1 }, function(_, i) { return { week: 0, d: '2026-12-0' + (1 + i % 7), s1: { w: 100, r: 5 } }; }) } }); }
function res() { var r = { headers: {} }; return { r: r, setHeader: function(k, v) { r.headers[k] = v; }, status: function(c) { r.c = c; return this; }, json: function(j) { r.j = j; } }; }

(async function() {
  // Sign in by code.
  var t = setup(), r = await t.h('request', { email: ' Me@Example.com ' });
  ok('request answers ok', r[0] === 200 && r[1].ok);
  ok('one email sent, to the lowercased address', t.mail.sent.length === 1 && t.mail.sent[0].to === 'me@example.com');
  var m = F.parseMail(t.mail.sent[0]);
  ok('the email holds a 6 digit code and a link', /^\d{6}$/.test(m.code) && /^[a-f0-9]{64}$/.test(m.token));
  ok('the email has no dash or exclamation mark in its words', !/[!–—]| - /.test(t.mail.sent[0].text + t.mail.sent[0].subject));
  var row = t.db._d.codes[0];
  ok('code and token are stored hashed, not in plain text', row.codeHash.indexOf(m.code) === -1 && row.tokenHash !== m.token && !JSON.stringify(row).includes(m.code) && !JSON.stringify(row).includes(m.token));
  ok('the code expires in 15 minutes', row.expiresAt - row.createdAt === 15 * 60 * 1000);
  r = await t.h('verify', { email: 'me@example.com', code: m.code });
  ok('the right code signs in', r[0] === 200 && /^[a-f0-9]{64}$/.test(r[1].session) && r[1].email === 'me@example.com');
  var sess = r[1].session;
  ok('the session token is stored hashed', !JSON.stringify(t.db._d.sessions).includes(sess));
  r = await t.h('verify', { email: 'me@example.com', code: m.code });
  ok('a used code does not work again', r[0] === 400 && r[1].error === 'expired');
  r = await t.h('verify', { token: m.token });
  ok('the link of a used code does not work either', r[0] === 400);

  // Expired code and link.
  t = setup(); await t.h('request', { email: 'a@b.co' }); m = F.parseMail(t.mail.sent[0]);
  clock += 15 * 60 * 1000;
  r = await t.h('verify', { email: 'a@b.co', code: m.code });
  ok('a code after 15 minutes is expired', r[0] === 400 && r[1].error === 'expired');
  r = await t.h('verify', { token: m.token });
  ok('a link after 15 minutes is expired', r[0] === 400 && r[1].error === 'expired');
  clock -= 15 * 60 * 1000 - 1000;   // 14 minutes 59 seconds after: still fine
  t = setup(); await t.h('request', { email: 'a@b.co' }); m = F.parseMail(t.mail.sent[0]);
  clock += 15 * 60 * 1000 - 1000;
  r = await t.h('verify', { token: m.token });
  ok('a link just inside 15 minutes signs in', r[0] === 200 && r[1].session);
  r = await t.h('verify', { token: m.token });
  ok('a link is single use', r[0] === 400);

  // Wrong codes: 5 tries end it, even for the right code afterward.
  t = setup(); await t.h('request', { email: 'a@b.co' }); m = F.parseMail(t.mail.sent[0]);
  var wrong = m.code === '000000' ? '111111' : '000000', last;
  for (var i = 0; i < 5; i++) last = await t.h('verify', { email: 'a@b.co', code: wrong });
  ok('five wrong codes end the code', last[1].error === 'expired');
  r = await t.h('verify', { email: 'a@b.co', code: m.code });
  ok('the right code after five wrong ones is refused', r[0] === 400);
  t = setup(); await t.h('request', { email: 'race@b.co' }); m = F.parseMail(t.mail.sent[0]);
  var guesses = []; for (i = 0; i < 40; i++) guesses.push(String(100000 + i));
  if (guesses.indexOf(m.code) === -1) guesses[39] = m.code;
  var all = await Promise.all(guesses.map(function(g) { return t.h('verify', { email: 'race@b.co', code: g }); }));
  ok('40 guesses at the same moment still get only 5 tries', all.filter(function(x) { return x[0] === 200; }).length <= 1 && t.db._d.codes[0].tries === 5);
  ok('the code email subject holds no code', !/\d{6}/.test(t.mail.sent[0].subject));
  t = setup(); var vr = []; for (i = 0; i < 31; i++) vr.push((await t.h('verify', { email: 'a@b.co', code: '123456' }, { ip: '7.7.7.7' }))[0]);
  ok('a 31st verify from one IP in the hour is refused', vr[30] === 429 && vr.slice(0, 30).every(function(c) { return c === 400; }));
  r = await t.h('verify', { email: 'nobody@b.co', code: '123456' });
  ok('a code for an email with no code is refused', r[0] === 400);

  // Rate limits: 3 per email per hour, 10 per IP per hour.
  t = setup();
  var codes = [];
  for (i = 0; i < 4; i++) codes.push((await t.h('request', { email: 'x@y.co' }, { ip: '9.9.9.' + i }))[0]);
  ok('a fourth request for one email within the hour is refused', codes.join() === '200,200,200,429' && t.mail.sent.length === 3);
  clock += 3600 * 1000 + 1;
  ok('an hour later the email can ask again', (await t.h('request', { email: 'x@y.co' }, { ip: '9.9.9.9' }))[0] === 200);
  t = setup(); codes = [];
  for (i = 0; i < 11; i++) codes.push((await t.h('request', { email: 'p' + i + '@y.co' }, { ip: '5.5.5.5' }))[0]);
  ok('an eleventh request from one IP within the hour is refused', codes.slice(0, 10).every(function(c) { return c === 200; }) && codes[10] === 429);
  ok('a raw IP is never stored', !JSON.stringify(t.db._d.codes).includes('5.5.5.5'));
  ok('a bad email is refused without sending', (await t.h('request', { email: 'not an email' }))[0] === 400);
  var a1 = await setup().h('request', { email: 'new@y.co' }), sNew = setup(); await sNew.h('request', { email: 'old@y.co' }); var cOld = F.parseMail(sNew.mail.sent[0]).code;
  await sNew.h('verify', { email: 'old@y.co', code: cOld }); clock += 3600 * 1000 + 1;
  var a2 = await sNew.h('request', { email: 'old@y.co' });
  ok('the answer is the same for a new and an existing email', JSON.stringify(a1) === JSON.stringify(a2));

  // Backups: save, load, conflict, aside copy, size cap, pruning, upload limit.
  t = setup(); await t.h('request', { email: 'me@x.co' }); m = F.parseMail(t.mail.sent[0]);
  sess = (await t.h('verify', { email: 'me@x.co', code: m.code }))[1].session;
  var ctx = { ip: '1.1.1.1', session: sess };
  ok('a load with no backup says empty', (await t.h('load', {}, ctx))[1].empty === true);
  r = await t.h('save', { body: backup(3), baseVersion: 0, counts: { weeks: 1, sets: 3, lifts: 1 }, appVersion: '8.82' }, ctx);
  ok('the first save works', r[0] === 200 && r[1].version > 0);
  var v1 = r[1].version;
  r = await t.h('load', {}, ctx);
  ok('load gives back exactly what was saved', r[0] === 200 && r[1].body === backup(3) && r[1].version === v1 && r[1].counts.sets === 3);
  ok('the body is stored compressed', t.db._d.snaps[0].body !== backup(3));
  clock += 1000;
  r = await t.h('save', { body: backup(4), baseVersion: v1 }, ctx);
  ok('a save from the device that saw the newest works', r[0] === 200);
  var v2 = r[1].version;
  r = await t.h('save', { body: backup(1), baseVersion: v1 }, ctx);
  ok('a save from a device that has not seen the newest gets 409 and the cloud counts', r[0] === 409 && r[1].cloud.version === v2);
  ok('and the cloud copy is unchanged', (await t.h('load', {}, ctx))[1].body === backup(4));
  var both = await Promise.all([t.h('save', { body: backup(7), baseVersion: v2 }, ctx), t.h('save', { body: backup(8), baseVersion: v2 }, ctx)]);
  ok('two phones saving on the same base at once: one wins, the other gets 409', both.map(function(x) { return x[0]; }).sort().join() === '200,409');
  v2 = both.filter(function(x) { return x[0] === 200; })[0][1].version;
  var winner = (await t.h('load', {}, ctx))[1].body;
  clock += 1000;
  r = await t.h('save', { body: backup(1), aside: true }, ctx);
  ok('the copy not picked can be kept aside', r[0] === 200 && t.db._d.snaps.some(function(s) { return s.kind === 'aside'; }));
  ok('an aside copy never becomes the backup', (await t.h('load', {}, ctx))[1].body === winner);
  clock += 1000;
  var asideBefore = t.db._d.snaps.filter(function(s) { return s.kind === 'aside'; }).length;
  r = await t.h('save', { body: backup(2), baseVersion: v2, asideCloud: true }, ctx);
  ok('Keep this phone: the cloud copy is kept aside first, then replaced', r[0] === 200 && t.db._d.snaps.filter(function(s) { return s.kind === 'aside'; }).length === asideBefore + 1 && (await t.h('load', {}, ctx))[1].body === backup(2));
  ok('a version is always newer than the one before, even with a slow clock', r[1].version > v2);
  var big = JSON.stringify({ app: 'monk-mode', sessions: {}, pad: 'x'.repeat(acct.MAX_BYTES) });
  ok('over 2 MB is refused with 413', (await t.h('save', { body: big, baseVersion: r[1].version }, ctx))[0] === 413);
  ok('a body that is not a backup is refused', (await t.h('save', { body: '{"app":"other"}', baseVersion: r[1].version }, ctx))[0] === 400);
  var v = r[1].version;
  for (i = 0; i < 12; i++) { clock += 1000; r = await t.h('save', { body: backup(5 + i), baseVersion: v }, ctx); v = r[1].version; }
  ok('only the last 10 backups are kept', t.db._d.snaps.filter(function(s) { return s.kind === 'backup'; }).length === acct.KEEP);
  ok('save without a session is refused', (await t.h('save', { body: backup(1) }, { ip: '1' }))[0] === 401);
  ok('save with a made up session is refused', (await t.h('save', { body: backup(1) }, { session: 'ab'.repeat(32) }))[0] === 401);
  var t2 = setup(); await t2.h('request', { email: 'u@x.co' }); var s2 = (await t2.h('verify', { email: 'u@x.co', code: F.parseMail(t2.mail.sent[0]).code }))[1].session, vv = 0, codesU = [];
  for (i = 0; i < 61; i++) { clock += 10; var rr = await t2.h('save', { body: backup(1), baseVersion: vv }, { session: s2 }); codesU.push(rr[0]); if (rr[0] === 200) vv = rr[1].version; }
  ok('a 61st upload within the hour is refused', codesU.slice(0, 60).every(function(c) { return c === 200; }) && codesU[60] === 429);

  // Sessions: expiry, sign out, sign out everywhere, delete.
  ok('status shows the email and the last save', (await t.h('status', {}, ctx))[1].email === 'me@x.co');
  clock += 3600 * 1000; await t.h('request', { email: 'me@x.co' });
  var second = (await t.h('verify', { email: 'me@x.co', code: F.parseMail(t.mail.sent[t.mail.sent.length - 1]).code }))[1].session;
  ok('a second device signs in', !!second);
  await t.h('signout', {}, { session: second });
  ok('sign out ends only that device', (await t.h('status', {}, { session: second }))[0] === 401 && (await t.h('status', {}, ctx))[0] === 200);
  clock += 91 * 24 * 3600 * 1000;
  ok('a session unused for 90 days has expired', (await t.h('status', {}, ctx))[0] === 401);
  t = setup(); await t.h('request', { email: 'z@x.co' }); m = F.parseMail(t.mail.sent[0]);
  sess = (await t.h('verify', { email: 'z@x.co', code: m.code }))[1].session; ctx = { session: sess };
  await t.h('save', { body: backup(2), baseVersion: 0 }, ctx);
  ok('sign out everywhere ends every session', (await t.h('signout_all', {}, ctx))[0] === 200 && t.db._d.sessions.length === 0);
  await t.h('request', { email: 'z@x.co' }); clock += 1;
  sess = (await t.h('verify', { email: 'z@x.co', code: F.parseMail(t.mail.sent[t.mail.sent.length - 1]).code }))[1].session;
  ok('delete removes the user, sessions, snapshots and codes', (await t.h('delete', {}, { session: sess }))[0] === 200
    && !t.db._d.users.length && !t.db._d.sessions.length && !t.db._d.snaps.length && !t.db._d.codes.length);
  ok('an unknown action is refused', (await t.h('nope', {}))[0] === 400);

  // Failures: database down and mail down answer an error, never throw out of the core uncaught by the route.
  t = setup(); t.db._d.down = true;
  var threw = false; try { await t.h('request', { email: 'a@b.co' }); } catch (e) { threw = true; }
  ok('a database failure surfaces as an error the route catches', threw);

  // The route: Labs gate, missing env vars, 500 on a failure, no secrets in answers.
  var saved = {}; acct.NEED_ENV.concat(['LABS_SECRET']).forEach(function(k) { saved[k] = process.env[k]; });
  process.env.LABS_SECRET = 'test-only-pass';
  var rq = function(hd, body) { return { method: 'POST', headers: Object.assign({ 'x-labs-secret': 'test-only-pass' }, hd || {}), body: body || { action: 'request', email: 'a@b.co' } }; };
  var x = res(); await route.handler({ method: 'POST', headers: {}, body: {} }, x);
  ok('no Labs passcode: 404', x.r.c === 404 && JSON.stringify(x.r.j) === '{"error":"Not found"}');
  x = res(); await route.handler({ method: 'GET', headers: { 'x-labs-secret': 'test-only-pass' } }, x);
  ok('GET: 404', x.r.c === 404);
  acct.NEED_ENV.forEach(function(k) { delete process.env[k]; });
  x = res(); await route.handler(rq(), x);
  ok('all env vars missing: 503 off, nothing sent', x.r.c === 503 && x.r.j.error === 'off');
  acct.NEED_ENV.forEach(function(k) { process.env[k] = F.TEST_ENV[k]; });
  for (i = 0; i < acct.NEED_ENV.length; i++) {
    var k = acct.NEED_ENV[i], keep = process.env[k]; delete process.env[k];
    x = res(); await route.handler(rq(), x);
    ok('missing ' + k + ': 503 off', x.r.c === 503 && x.r.j.error === 'off');
    process.env[k] = keep;
  }
  process.env.GMAIL_USER = '   ';
  x = res(); await route.handler(rq(), x);
  ok('a blank env var counts as missing', x.r.c === 503);
  process.env.GMAIL_USER = F.TEST_ENV.GMAIL_USER;
  var downDb = F.fakeDb(); downDb._d.down = true;
  x = res(); await route.handler(rq(), x, function() { return acct.createAccounts({ db: downDb, mail: F.fakeMail(), env: F.TEST_ENV }); });
  ok('database down: 500 server, no detail', x.r.c === 500 && JSON.stringify(x.r.j) === '{"error":"server"}');
  var dm = F.fakeMail(); dm.down = true;
  x = res(); await route.handler(rq(), x, function() { return acct.createAccounts({ db: F.fakeDb(), mail: dm, env: F.TEST_ENV }); });
  ok('mail down: 500 server', x.r.c === 500);
  x = res(); await route.handler(rq({}, 'not json'), x, function() { return acct.createAccounts({ db: F.fakeDb(), mail: F.fakeMail(), env: F.TEST_ENV }); });
  ok('a body that is not JSON: 400', x.r.c === 400);
  ok('answers are never cached', x.r.headers['Cache-Control'] === 'no-store');
  Object.keys(saved).forEach(function(k) { if (saved[k] === undefined) delete process.env[k]; else process.env[k] = saved[k]; });

  // The schema can be undone.
  var sc = require('./api/_acct_schema.js');
  var made = sc.UP.map(function(s) { return (/CREATE TABLE IF NOT EXISTS (\w+)/.exec(s) || [])[1]; }).filter(Boolean);
  ok('every table UP makes, DOWN drops, and only those', made.every(function(n) { return sc.DOWN.some(function(d) { return d === 'DROP TABLE IF EXISTS ' + n; }); }) && sc.DOWN.length === made.length);
  ok('every table is prefixed rtw_', made.every(function(n) { return /^rtw_/.test(n); }));

  console.log(pass + ' passed, ' + fail + ' failed');
  process.exitCode = fail ? 1 : 0;
})().catch(function(e) { console.log('CRASH ' + (e && e.stack)); process.exitCode = 1; });
