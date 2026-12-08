// node scripts/migrate.js up|down. Runs the accounts schema against DATABASE_URL from your own shell.
// down drops only the rtw_ tables the accounts feature made. Needs npm install first (for the Neon driver).
'use strict';
var schema = require('../api/_acct_schema.js');
var dir = process.argv[2];
if (dir !== 'up' && dir !== 'down') { console.log('Usage: node scripts/migrate.js up|down'); process.exit(1); }
if (!process.env.DATABASE_URL) { console.log('DATABASE_URL is not set in this shell.'); process.exit(1); }
var sql = require('@neondatabase/serverless').neon(process.env.DATABASE_URL);
(async function() {
  var list = dir === 'up' ? schema.UP : schema.DOWN;
  for (var i = 0; i < list.length; i++) await sql.query(list[i], []);
  console.log('Done: ' + dir + ', ' + list.length + ' statements.');
})().catch(function(e) { console.log('Failed: ' + (e && e.message ? e.message.replace(/postgres(ql)?:\/\/\S+/g, '[url]') : 'error')); process.exit(1); });
