// Neon Postgres adapter for api/_acct.js. Parameterized SQL only. The driver is loaded on first use, so a
// missing package or a missing DATABASE_URL can never break anything outside the accounts endpoint.
'use strict';
var schema = require('./_acct_schema.js');

function neonDb(url) {
  var sql = null, ready = null;
  function q(text, params) {
    if (!sql) { var neon = require('@neondatabase/serverless').neon; sql = neon(url); }
    return sql.query(text, params || []);
  }
  //  The schema is created once per warm instance. A failure is not cached, so the next call tries again.
  async function ensure() {
    if (!ready) ready = (async function() { for (var i = 0; i < schema.UP.length; i++) await q(schema.UP[i]); })().catch(function(e) { ready = null; throw e; });
    return ready;
  }
  async function run(text, params) { await ensure(); return q(text, params); }
  function num(v) { return v == null ? v : Number(v); }
  function code(r) { return r && { id: num(r.id), email: r.email, codeHash: r.code_hash, expiresAt: num(r.expires_at), usedAt: num(r.used_at), tries: r.tries }; }
  function snap(r) { return r && { id: num(r.id), version: num(r.version), createdAt: num(r.created_at), counts: r.counts, body: r.body }; }

  return {
    countCodes: async function(o) {
      var rows = o.email
        ? await run('SELECT count(*)::int AS n FROM rtw_codes WHERE email = $1 AND created_at > $2', [o.email, o.since])
        : await run('SELECT count(*)::int AS n FROM rtw_codes WHERE ip_hash = $1 AND created_at > $2', [o.ipHash, o.since]);
      return rows[0].n;
    },
    insertCode: async function(c) {
      //  Codes older than a day are useless; clear them as new ones come in.
      await run('DELETE FROM rtw_codes WHERE created_at < $1', [c.createdAt - 24 * 3600 * 1000]);
      await run('INSERT INTO rtw_codes (email, token_hash, code_hash, ip_hash, created_at, expires_at) VALUES ($1, $2, $3, $4, $5, $6)',
        [c.email, c.tokenHash, c.codeHash, c.ipHash, c.createdAt, c.expiresAt]);
    },
    codeByToken: async function(h) { return code((await run('SELECT * FROM rtw_codes WHERE token_hash = $1 ORDER BY id DESC LIMIT 1', [h]))[0]); },
    latestCode: async function(email) { return code((await run('SELECT * FROM rtw_codes WHERE email = $1 ORDER BY id DESC LIMIT 1', [email]))[0]); },
    //  Atomic: returns the new try count, or null when the code is used or out of tries.
    claimTry: async function(id, max) {
      var r = await run('UPDATE rtw_codes SET tries = tries + 1 WHERE id = $1 AND tries < $2 AND used_at IS NULL RETURNING tries', [id, max]);
      return r.length ? r[0].tries : null;
    },
    //  Single use: only one caller can turn used_at from empty to set.
    useCode: async function(id, t) { return (await run('UPDATE rtw_codes SET used_at = $2 WHERE id = $1 AND used_at IS NULL RETURNING id', [id, t])).length === 1; },
    upsertUser: async function(email, t) {
      var r = await run('INSERT INTO rtw_users (email, created_at, last_seen_at) VALUES ($1, $2, $2) ON CONFLICT (email) DO UPDATE SET last_seen_at = $2 RETURNING id', [email, t]);
      return { id: num(r[0].id) };
    },
    insertSession: async function(s) {
      await run('INSERT INTO rtw_sessions (user_id, token_hash, created_at, last_used_at, expires_at) VALUES ($1, $2, $3, $3, $4)', [s.userId, s.tokenHash, s.createdAt, s.expiresAt]);
    },
    sessionByHash: async function(h) {
      var r = (await run('SELECT s.id, s.user_id, s.expires_at, u.email FROM rtw_sessions s JOIN rtw_users u ON u.id = s.user_id WHERE s.token_hash = $1', [h]))[0];
      return r && { id: num(r.id), userId: num(r.user_id), email: r.email, expiresAt: num(r.expires_at) };
    },
    touchSession: async function(id, t, exp) { await run('UPDATE rtw_sessions SET last_used_at = $2, expires_at = $3 WHERE id = $1', [id, t, exp]); },
    deleteSession: async function(id) { await run('DELETE FROM rtw_sessions WHERE id = $1', [id]); },
    deleteSessions: async function(userId) { await run('DELETE FROM rtw_sessions WHERE user_id = $1', [userId]); },
    countRate: async function(k, since) { return (await run('SELECT count(*)::int AS n FROM rtw_rate WHERE k = $1 AND at > $2', [k, since]))[0].n; },
    addRate: async function(k, t) {
      await run('DELETE FROM rtw_rate WHERE at < $1', [t - 2 * 3600 * 1000]);
      await run('INSERT INTO rtw_rate (k, at) VALUES ($1, $2)', [k, t]);
    },
    newestSnapshot: async function(userId, kind, withBody) {
      return snap((await run('SELECT id, version, created_at, counts' + (withBody ? ', body' : '') + ' FROM rtw_snapshots WHERE user_id = $1 AND kind = $2 ORDER BY version DESC, id DESC LIMIT 1', [userId, kind]))[0]);
    },
    insertSnapshot: async function(s) {
      await run('INSERT INTO rtw_snapshots (user_id, kind, version, app_version, counts, bytes, created_at, body) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)',
        [s.userId, s.kind, s.version, s.appVersion, JSON.stringify(s.counts), s.bytes, s.createdAt, s.body]);
    },
    //  False when another save took this version first (unique index), so the caller answers 409.
    insertBackup: async function(s) {
      try { await this.insertSnapshot(s); return true; }
      catch (e) { if (e && e.code === '23505') return false; throw e; }
    },
    copyAside: async function(id, t) {
      await run("INSERT INTO rtw_snapshots (user_id, kind, version, app_version, counts, bytes, created_at, body) SELECT user_id, 'aside', version, app_version, counts, bytes, $2, body FROM rtw_snapshots WHERE id = $1", [id, t]);
    },
    prune: async function(userId, kind, keep) {
      await run('DELETE FROM rtw_snapshots WHERE user_id = $1 AND kind = $2 AND id NOT IN (SELECT id FROM rtw_snapshots WHERE user_id = $1 AND kind = $2 ORDER BY created_at DESC, id DESC LIMIT $3)', [userId, kind, keep]);
    },
    deleteUser: async function(userId, email) {
      await run('DELETE FROM rtw_users WHERE id = $1', [userId]);   // sessions and snapshots go with it (ON DELETE CASCADE)
      await run('DELETE FROM rtw_codes WHERE email = $1', [email]);
    }
  };
}
module.exports = { neonDb: neonDb, schema: schema };
