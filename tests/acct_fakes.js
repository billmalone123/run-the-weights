// Fake adapters for api/_acct.js: an in memory database with the same methods as api/_acct_db.js and a mail
// sender that keeps what it would have sent. Tests only. No network, no real keys.
'use strict';
function fakeDb() {
  var d = { users: [], codes: [], sessions: [], snaps: [], id: 1, down: false };
  function up() { if (d.down) throw new Error('database down'); }
  function nid() { return d.id++; }
  return {
    _d: d,
    countCodes: async function(o) { up(); return d.codes.filter(function(c) { return (o.email ? c.email === o.email : c.ipHash === o.ipHash) && c.createdAt > o.since; }).length; },
    insertCode: async function(c) { up(); d.codes.push(Object.assign({ id: nid(), usedAt: null, tries: 0 }, c)); },
    codeByToken: async function(h) { up(); return d.codes.filter(function(c) { return c.tokenHash === h; }).slice(-1)[0] || null; },
    latestCode: async function(email) { up(); return d.codes.filter(function(c) { return c.email === email; }).slice(-1)[0] || null; },
    claimTry: async function(id, max) { up(); var c = d.codes.filter(function(x) { return x.id === id && !x.usedAt && x.tries < max; })[0]; if (!c) return null; c.tries++; return c.tries; },
    useCode: async function(id, t) { up(); var c = d.codes.filter(function(x) { return x.id === id && !x.usedAt; })[0]; if (!c) return false; c.usedAt = t; return true; },
    upsertUser: async function(email, t) { up(); var u = d.users.filter(function(x) { return x.email === email; })[0]; if (!u) { u = { id: nid(), email: email, createdAt: t }; d.users.push(u); } u.lastSeenAt = t; return { id: u.id }; },
    insertSession: async function(s) { up(); d.sessions.push(Object.assign({ id: nid() }, s)); },
    sessionByHash: async function(h) {
      up(); var s = d.sessions.filter(function(x) { return x.tokenHash === h; })[0]; if (!s) return null;
      var u = d.users.filter(function(x) { return x.id === s.userId; })[0];
      return { id: s.id, userId: s.userId, email: u && u.email, expiresAt: s.expiresAt };
    },
    touchSession: async function(id, t, exp) { up(); d.sessions.forEach(function(s) { if (s.id === id) { s.lastUsedAt = t; s.expiresAt = exp; } }); },
    deleteSession: async function(id) { up(); d.sessions = d.sessions.filter(function(s) { return s.id !== id; }); },
    deleteSessions: async function(userId) { up(); d.sessions = d.sessions.filter(function(s) { return s.userId !== userId; }); },
    countRate: async function(k, since) { up(); return (d.rate || []).filter(function(r) { return r.k === k && r.at > since; }).length; },
    addRate: async function(k, t) { up(); (d.rate = d.rate || []).push({ k: k, at: t }); },
    newestSnapshot: async function(userId, kind) {
      up(); var l = d.snaps.filter(function(s) { return s.userId === userId && s.kind === kind; }).sort(function(a, b) { return a.version - b.version || a.id - b.id; });
      return l.length ? Object.assign({}, l[l.length - 1]) : null;
    },
    insertSnapshot: async function(s) { up(); d.snaps.push(Object.assign({ id: nid() }, s)); },
    insertBackup: async function(s) { up(); if (d.snaps.some(function(x) { return x.kind === 'backup' && x.userId === s.userId && x.version === s.version; })) return false; d.snaps.push(Object.assign({ id: nid() }, s)); return true; },
    copyAside: async function(id, t) { up(); var s = d.snaps.filter(function(x) { return x.id === id; })[0]; if (s) d.snaps.push(Object.assign({}, s, { id: nid(), kind: 'aside', createdAt: t })); },
    prune: async function(userId, kind, keep) {
      up(); var mine = d.snaps.filter(function(s) { return s.userId === userId && s.kind === kind; }).sort(function(a, b) { return b.createdAt - a.createdAt || b.id - a.id; });
      var drop = mine.slice(keep).map(function(s) { return s.id; });
      d.snaps = d.snaps.filter(function(s) { return drop.indexOf(s.id) === -1; });
    },
    deleteUser: async function(userId, email) {
      up(); d.users = d.users.filter(function(u) { return u.id !== userId; });
      d.sessions = d.sessions.filter(function(s) { return s.userId !== userId; });
      d.snaps = d.snaps.filter(function(s) { return s.userId !== userId; });
      d.codes = d.codes.filter(function(c) { return c.email !== email; });
    }
  };
}
function fakeMail() {
  var sent = [], m = { sent: sent, down: false, send: async function(x) { if (m.down) throw new Error('mail down'); sent.push(x); } };
  return m;
}
//  Reads the code and the link token out of a sent sign in email.
function parseMail(x) {
  var c = /code is (\d{6})/.exec(x.text), t = /#signin=([a-f0-9]{64})/.exec(x.text);
  return { code: c && c[1], token: t && t[1] };
}
//  Values for tests only, never real ones.
var TEST_ENV = { DATABASE_URL: 'postgres://test-only', SESSION_SECRET: 'test-only-session-secret', APP_URL: 'http://localhost:8810',
  GMAIL_USER: 'test-only@example.com', GMAIL_APP_PASSWORD: 'test-only', MAIL_FROM: 'Run the Weights <test-only@example.com>' };
module.exports = { fakeDb: fakeDb, fakeMail: fakeMail, parseMail: parseMail, TEST_ENV: TEST_ENV };
