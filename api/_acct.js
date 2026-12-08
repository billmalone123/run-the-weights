// Accounts and cloud backup core (Labs flag accounts_backup). Underscore file: Vercel does not route it.
// The database and the mail sender are adapters passed in, so tests run with fakes and the real ones can be
// swapped (Neon and Gmail SMTP today, Resend later). Nothing here logs a body, a code or a token.
'use strict';
var crypto = require('crypto');
var zlib = require('zlib');

var NEED_ENV = ['DATABASE_URL', 'SESSION_SECRET', 'APP_URL', 'GMAIL_USER', 'GMAIL_APP_PASSWORD', 'MAIL_FROM'];
function missingEnv(env) { return NEED_ENV.filter(function(k) { return typeof env[k] !== 'string' || !env[k].trim(); }); }

var CODE_MS = 15 * 60 * 1000;            // a code and a link work for 15 minutes
var SESSION_MS = 90 * 24 * 3600 * 1000;  // a session lasts 90 days, renewed on use
var HOUR = 3600 * 1000;
var MAX_BYTES = 2 * 1024 * 1024;         // 2 MB of export JSON per upload
var KEEP = 10;                           // snapshots kept per user, per kind
var LIMITS = { perEmail: 3, perIp: 10, tries: 5, uploads: 60, verifyPerIp: 30 };

function createAccounts(o) {
  var db = o.db, mail = o.mail, env = o.env, now = o.now || Date.now, rand = o.rand || crypto.randomBytes;
  function mac(s) { return crypto.createHmac('sha256', env.SESSION_SECRET).update(String(s)).digest('hex'); }
  function same(a, b) { var x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && crypto.timingSafeEqual(x, y); }
  function cleanEmail(e) { e = String(e || '').trim().toLowerCase(); return e.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e) ? e : null; }
  function newCode() { return String(rand(4).readUInt32BE(0) % 1000000).padStart(6, '0'); }
  function cleanCounts(c) {
    var out = {};
    ['weeks', 'sets', 'lifts'].forEach(function(k) { var v = c && +c[k]; out[k] = isFinite(v) && v >= 0 && v < 1e7 ? Math.floor(v) : 0; });
    return out;
  }

  //  Same answer whether or not the email has an account, so nobody can find out who uses the app.
  async function requestCode(b, ctx) {
    var email = cleanEmail(b.email);
    if (!email) return [400, { error: 'bad_email' }];
    var t = now(), ipHash = mac('ip:' + (ctx.ip || ''));
    if (await db.countCodes({ email: email, since: t - HOUR }) >= LIMITS.perEmail) return [429, { error: 'slow_down' }];
    if (await db.countCodes({ ipHash: ipHash, since: t - HOUR }) >= LIMITS.perIp) return [429, { error: 'slow_down' }];
    var token = rand(32).toString('hex'), code = newCode();
    await db.insertCode({ email: email, tokenHash: mac('t:' + token), codeHash: mac('c:' + email + ':' + code), ipHash: ipHash, createdAt: t, expiresAt: t + CODE_MS });
    var base = String(env.APP_URL).replace(/\/+$/, '');
    await mail.send({
      to: email,
      subject: 'Your Run the Weights sign in code',
      text: 'Your sign in code is ' + code + '. It works for 15 minutes, once.\n\n'
        + 'Or open this link on the phone you want to back up:\n' + base + '/#signin=' + token + '\n\n'
        + 'If you did not ask for this, ignore this email. Nothing changes.'
    });
    return [200, { ok: true }];
  }

  async function startSession(email, t) {
    var user = await db.upsertUser(email, t), tok = rand(32).toString('hex');
    await db.insertSession({ userId: user.id, tokenHash: mac('s:' + tok), createdAt: t, expiresAt: t + SESSION_MS });
    return [200, { ok: true, session: tok, email: email }];
  }

  //  A code or a link: single use, 15 minutes, 5 wrong tries end it.
  async function verify(b, ctx) {
    var t = now(), row, ipKey = 'v:' + mac('ip:' + (ctx.ip || ''));
    if (await db.countRate(ipKey, t - HOUR) >= LIMITS.verifyPerIp) return [429, { error: 'slow_down' }];
    await db.addRate(ipKey, t);
    if (b.token) {
      if (!/^[a-f0-9]{64}$/.test(String(b.token))) return [400, { error: 'expired' }];
      row = await db.codeByToken(mac('t:' + b.token));
      if (!row || row.usedAt || row.expiresAt <= t || row.tries >= LIMITS.tries) return [400, { error: 'expired' }];
    } else {
      var email = cleanEmail(b.email), code = String(b.code || '').replace(/\D/g, '');
      if (!email || code.length !== 6) return [400, { error: 'wrong' }];
      row = await db.latestCode(email);
      if (!row || row.usedAt || row.expiresAt <= t || row.tries >= LIMITS.tries) return [400, { error: 'expired' }];
      //  The try is claimed before the compare, so guesses sent at the same moment still get 5 tries in all.
      var tries = await db.claimTry(row.id, LIMITS.tries);
      if (tries == null) return [400, { error: 'expired' }];
      if (!same(row.codeHash, mac('c:' + email + ':' + code))) return [400, { error: tries >= LIMITS.tries ? 'expired' : 'wrong' }];
    }
    if (!await db.useCode(row.id, t)) return [400, { error: 'expired' }];   // someone used it a moment ago
    return startSession(row.email, t);
  }

  async function auth(ctx) {
    var tok = String(ctx.session || '');
    if (!/^[a-f0-9]{64}$/.test(tok)) return null;
    var t = now(), s = await db.sessionByHash(mac('s:' + tok));
    if (!s || s.expiresAt <= t) return null;
    await db.touchSession(s.id, t, t + SESSION_MS);
    return s;
  }

  function meta(row) { return row ? { version: row.version, savedAt: row.createdAt, counts: row.counts } : null; }

  //  Upload. kind backup is the copy a restore uses; kind aside is a copy kept before a choice replaces it.
  //  The cloud is never overwritten by a device that has not seen the newest backup (409).
  async function save(b, ctx) {
    var s = await auth(ctx);
    if (!s) return [401, { error: 'signed_out' }];
    var body = typeof b.body === 'string' ? b.body : '';
    if (Buffer.byteLength(body) > MAX_BYTES) return [413, { error: 'too_large' }];
    var data = null; try { data = JSON.parse(body); } catch (e) {}
    if (!data || data.app !== 'monk-mode' || !data.sessions || typeof data.sessions !== 'object') return [400, { error: 'bad_backup' }];
    var t = now();
    if (await db.countRate('up:' + s.userId, t - HOUR) >= LIMITS.uploads) return [429, { error: 'slow_down' }];
    await db.addRate('up:' + s.userId, t);
    var row = { userId: s.userId, version: t, appVersion: String(b.appVersion || '').slice(0, 20), counts: cleanCounts(b.counts),
      bytes: Buffer.byteLength(body), createdAt: t, body: zlib.gzipSync(body).toString('base64') };
    if (b.aside === true) {
      row.kind = 'aside';
      await db.insertSnapshot(row);
      await db.prune(s.userId, 'aside', KEEP);
      return [200, { ok: true }];
    }
    var newest = await db.newestSnapshot(s.userId, 'backup');
    if (newest && Number(b.baseVersion) !== newest.version) return [409, { error: 'conflict', cloud: meta(newest) }];
    //  Keep this phone: the cloud copy it replaces is kept aside first.
    if (newest && b.asideCloud === true) await db.copyAside(newest.id, t);
    row.kind = 'backup';
    //  One backup per version: of two phones saving on the same base, the second gets 409 and the choice.
    row.version = newest ? newest.version + 1 : t;
    if (!await db.insertBackup(row)) return [409, { error: 'conflict', cloud: meta(await db.newestSnapshot(s.userId, 'backup')) }];
    await db.prune(s.userId, 'backup', KEEP);
    await db.prune(s.userId, 'aside', KEEP);
    return [200, { ok: true, version: row.version, savedAt: t }];
  }

  async function load(b, ctx) {
    var s = await auth(ctx);
    if (!s) return [401, { error: 'signed_out' }];
    var n = await db.newestSnapshot(s.userId, 'backup', true);
    if (!n) return [200, { ok: true, empty: true }];
    return [200, { ok: true, version: n.version, savedAt: n.createdAt, counts: n.counts, body: zlib.gunzipSync(Buffer.from(n.body, 'base64')).toString('utf8') }];
  }

  async function status(b, ctx) {
    var s = await auth(ctx);
    if (!s) return [401, { error: 'signed_out' }];
    var n = await db.newestSnapshot(s.userId, 'backup');
    return [200, { ok: true, email: s.email, last: meta(n) }];
  }

  async function signOut(b, ctx) { var s = await auth(ctx); if (s) await db.deleteSession(s.id); return [200, { ok: true }]; }
  async function signOutAll(b, ctx) { var s = await auth(ctx); if (!s) return [401, { error: 'signed_out' }]; await db.deleteSessions(s.userId); return [200, { ok: true }]; }
  //  Delete my account and data: the user, every session, every snapshot and every code for the email, at once.
  async function deleteAccount(b, ctx) { var s = await auth(ctx); if (!s) return [401, { error: 'signed_out' }]; await db.deleteUser(s.userId, s.email); return [200, { ok: true }]; }

  var ACTIONS = { request: requestCode, verify: verify, save: save, load: load, status: status, signout: signOut, signout_all: signOutAll, delete: deleteAccount };
  async function handle(action, b, ctx) {
    var f = Object.prototype.hasOwnProperty.call(ACTIONS, action) ? ACTIONS[action] : null;
    if (!f) return [400, { error: 'bad_action' }];
    return f(b && typeof b === 'object' ? b : {}, ctx || {});
  }
  return { handle: handle };
}

module.exports = { createAccounts: createAccounts, missingEnv: missingEnv, NEED_ENV: NEED_ENV, LIMITS: LIMITS, CODE_MS: CODE_MS, MAX_BYTES: MAX_BYTES, KEEP: KEEP };
