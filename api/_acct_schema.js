// Accounts schema. UP is safe to run again (IF NOT EXISTS); DOWN removes every table it made, nothing else.
// The API runs UP on its first call. To roll back by hand: node scripts/migrate.js down (needs DATABASE_URL set
// in your own shell, never in a file). Every table starts with rtw_ so nothing else in the database is touched.
'use strict';
var UP = [
  'CREATE TABLE IF NOT EXISTS rtw_users (id bigserial PRIMARY KEY, email text UNIQUE NOT NULL, created_at bigint NOT NULL, last_seen_at bigint NOT NULL)',
  'CREATE TABLE IF NOT EXISTS rtw_codes (id bigserial PRIMARY KEY, email text NOT NULL, token_hash text NOT NULL, code_hash text NOT NULL, ip_hash text NOT NULL, '
    + 'created_at bigint NOT NULL, expires_at bigint NOT NULL, used_at bigint, tries int NOT NULL DEFAULT 0)',
  'CREATE INDEX IF NOT EXISTS rtw_codes_email ON rtw_codes (email, created_at)',
  'CREATE INDEX IF NOT EXISTS rtw_codes_ip ON rtw_codes (ip_hash, created_at)',
  'CREATE INDEX IF NOT EXISTS rtw_codes_token ON rtw_codes (token_hash)',
  'CREATE TABLE IF NOT EXISTS rtw_sessions (id bigserial PRIMARY KEY, user_id bigint NOT NULL REFERENCES rtw_users (id) ON DELETE CASCADE, '
    + 'token_hash text UNIQUE NOT NULL, created_at bigint NOT NULL, last_used_at bigint NOT NULL, expires_at bigint NOT NULL)',
  'CREATE TABLE IF NOT EXISTS rtw_snapshots (id bigserial PRIMARY KEY, user_id bigint NOT NULL REFERENCES rtw_users (id) ON DELETE CASCADE, '
    + 'kind text NOT NULL, version bigint NOT NULL, app_version text, counts jsonb, bytes int NOT NULL, created_at bigint NOT NULL, body text NOT NULL)',
  'CREATE INDEX IF NOT EXISTS rtw_snapshots_user ON rtw_snapshots (user_id, kind, version)',
  "CREATE UNIQUE INDEX IF NOT EXISTS rtw_snapshots_one_version ON rtw_snapshots (user_id, version) WHERE kind = 'backup'",
  'CREATE TABLE IF NOT EXISTS rtw_rate (id bigserial PRIMARY KEY, k text NOT NULL, at bigint NOT NULL)',
  'CREATE INDEX IF NOT EXISTS rtw_rate_k ON rtw_rate (k, at)'
];
var DOWN = [
  'DROP TABLE IF EXISTS rtw_rate',
  'DROP TABLE IF EXISTS rtw_snapshots',
  'DROP TABLE IF EXISTS rtw_sessions',
  'DROP TABLE IF EXISTS rtw_codes',
  'DROP TABLE IF EXISTS rtw_users'
];
module.exports = { UP: UP, DOWN: DOWN };
