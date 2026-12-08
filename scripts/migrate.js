// node scripts/migrate.js up|down [accounts|counts]. Runs the schema against DATABASE_URL from your own shell.
// With no second word it does both. down drops only the rtw_ tables these features made. Needs npm install first.
'use strict';
var schema = require('../api/_acct_schema.js'), counts = require('../api/_count.js');
var dir = process.argv[2], which = process.argv[3] || 'all';
if (dir !== 'up' && dir !== 'down') { console.log('Usage: node scripts/migrate.js up|down'); process.exit(1); }
if (!process.env.DATABASE_URL) { console.log('DATABASE_URL is not set in this shell.'); process.exit(1); }
var sql = require('@neondatabase/serverless').neon(process.env.DATABASE_URL);
(async function() {
  var a = which === 'counts' ? [] : (dir === 'up' ? schema.UP : schema.DOWN), c = which === 'accounts' ? [] : (dir === 'up' ? counts.UP : counts.DOWN);
  var list = dir === 'up' ? a.concat(c) : c.concat(a);
  for (var i = 0; i < list.length; i++) await sql.query(list[i], []);
  console.log('Done: ' + dir + ', ' + list.length + ' statements.');
})().catch(function(e) { console.log('Failed: ' + (e && e.message ? e.message.replace(/postgres(ql)?:\/\/\S+/g, '[url]') : 'error')); process.exit(1); });
