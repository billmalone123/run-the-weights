// node labsapi.js: api/labs.js answers 404 unless a POST carries the right secret.
// Uses a made up secret for the test only; the real LABS_SECRET is never read or printed.
var h = require('./api/labs.js'), pass = 0, fail = 0;
function run(m, hd) { var r = {}; h({ method: m, headers: hd }, { setHeader: function() {}, status: function(c) { r.c = c; return this; }, json: function(j) { r.j = j; } }); return r; }
function ok(n, c) { if (c) pass++; else { fail++; console.log('FAIL ' + n); } }
var saved = process.env.LABS_SECRET; delete process.env.LABS_SECRET;
ok('no LABS_SECRET set: 404', run('POST', { 'x-labs-secret': 'x' }).c === 404);
process.env.LABS_SECRET = 'test-only-pass';
ok('missing header: 404', run('POST', {}).c === 404);
ok('empty header: 404', run('POST', { 'x-labs-secret': '' }).c === 404);
ok('wrong secret: 404', run('POST', { 'x-labs-secret': 'nope' }).c === 404);
ok('right secret on GET: 404', run('GET', { 'x-labs-secret': 'test-only-pass' }).c === 404);
var r = run('POST', { 'x-labs-secret': 'test-only-pass' });
ok('right secret: 200 ok', r.c === 200 && r.j && r.j.ok === true);
ok('the 404 body says nothing about the secret', JSON.stringify(run('POST', {}).j) === '{"error":"Not found"}');
if (saved === undefined) delete process.env.LABS_SECRET; else process.env.LABS_SECRET = saved;
console.log(pass + ' passed, ' + fail + ' failed');
process.exitCode = fail ? 1 : 0;
