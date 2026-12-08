// Labs analytics core (flag analytics_debug, off for everyone). Counts four events per day and nothing else:
// no name, no account, no workout data, no IP address, no third party. The database is an adapter so tests use a fake.
'use strict';
var EVENTS = ['open', 'done', 'share', 'swap'];
var UP = [
  'CREATE TABLE IF NOT EXISTS rtw_counts (day text NOT NULL, event text NOT NULL, n bigint NOT NULL DEFAULT 0, PRIMARY KEY (day, event))'
];
var DOWN = ['DROP TABLE IF EXISTS rtw_counts'];
function createCounter(o) {
  var db = o.db, now = o.now || Date.now;
  return {
    record: async function(event) {
      if (EVENTS.indexOf(event) === -1) return [400, { error: 'bad_event' }];
      await db.bump(new Date(now()).toISOString().slice(0, 10), event);
      return [200, { ok: true }];
    }
  };
}
function neonCounts(url) {
  var sql = null, ready = null;
  function q(t, p) { if (!sql) sql = require('@neondatabase/serverless').neon(url); return sql.query(t, p || []); }
  async function ensure() {
    if (!ready) ready = (async function() { for (var i = 0; i < UP.length; i++) await q(UP[i]); })().catch(function(e) { ready = null; throw e; });
    return ready;
  }
  return {
    bump: async function(day, event) {
      await ensure();
      await q('INSERT INTO rtw_counts (day, event, n) VALUES ($1, $2, 1) ON CONFLICT (day, event) DO UPDATE SET n = rtw_counts.n + 1', [day, event]);
    }
  };
}
module.exports = { EVENTS: EVENTS, UP: UP, DOWN: DOWN, createCounter: createCounter, neonCounts: neonCounts };
