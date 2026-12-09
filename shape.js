// 8.86 run plan with no race ("Just getting in shape"): the ladder and the placement, run on the pure block of
// index.html between SHAPE PLAN START and SHAPE PLAN END. Run: node shape.js
var fs = require('fs'), vm = require('vm');
var html = fs.readFileSync(__dirname + '/index.html', 'utf8');
var a = html.indexOf('//  SHAPE PLAN START'), b = html.indexOf('//  SHAPE PLAN END');
if (a < 0 || b < a) { console.log('FAIL  the shape block markers'); process.exit(1); }
var ctx = {}; vm.createContext(ctx); vm.runInContext(html.slice(a, b) + '\nthis.api={SHAPE_LADDER:SHAPE_LADDER,SHAPE_NOW:SHAPE_NOW,SHAPE_HEAVY:SHAPE_HEAVY,shapeStartStep:shapeStartStep,shapeRun:shapeRun,shapeSteps:shapeSteps,shapePlace:shapePlace,shapeLongDay:shapeLongDay,generateShapePlan:generateShapePlan,shapeRunsMsg:shapeRunsMsg};', ctx);
var S = ctx.api, pass = 0, fail = 0;
function check(n, ok, d) { if (ok) { pass++; console.log('  PASS  ' + n); } else { fail++; console.log('  FAIL  ' + n + (d !== undefined ? '  ' + JSON.stringify(d) : '')); } }
var SPLITS = {
  arnold: ['chest','arms','legs','rest','chest-b','arms-b','legs-b'], ppl: ['push','pull','legs','rest','push-b','pull-b','legs-b'],
  pplul: ['push','pull','legs','upper','lower','rest','rest'], 'upper-lower': ['upper-a','lower-a','rest','upper-b','lower-b','rest','rest'],
  'full-body': ['fb-a','rest','fb-b','rest','fb-c','rest','rest'] };
var NO = function() { return false; };
function plan(now, dpw, split, weeks, hard) { return S.generateShapePlan({ now: now, dpw: dpw, weeks: weeks || 12, splitWeek: function() { return SPLITS[split]; }, hardWeek: hard || NO }); }

// Start steps from the four answers.
check('Not yet starts at step 1', S.shapeStartStep(0) === 1);
check('About 5 minutes starts at step 4 (run 5 minutes)', S.shapeStartStep(5) === 4 && S.SHAPE_LADDER[4].run === 5);
check('About 10 minutes starts at step 5 (run 8 minutes)', S.shapeStartStep(10) === 5 && S.SHAPE_LADDER[5].run === 8);
check('20 minutes or more starts at step 7 (20 minutes without stopping)', S.shapeStartStep(20) === 7 && S.shapeRun(7).text === '20 minutes easy, without stopping');
check('an unknown answer starts at step 1', S.shapeStartStep(15) === 1 && S.shapeStartStep(undefined) === 1);
// The ladder.
check('step 1 reads in words', S.shapeRun(1).text === 'Run 1 minute, walk 2 minutes, 7 times' && S.shapeRun(1).mins === 21);
var mins = [1,2,3,4,5,6,7,8,9,10].map(function(s) { return S.shapeRun(s).mins; });
check('every step is 20 to 35 minutes', mins.every(function(m) { return m >= 20 && m <= 35; }), mins);
check('no dash, slash, times sign or exclamation mark in any run text', [1,2,3,4,5,6,7,8,9,10].every(function(s) { return [false, true].every(function(l) { return !/[-‐-―\/×x!]\s|[‐-―\/×!]/.test(S.shapeRun(s, l).text); }); }));
check('the longer run is half again, capped at 60', S.shapeRun(10, true).mins === 53 && S.shapeRun(1, true).mins === 33 && [1,2,3,4,5,6,7,8,9,10].every(function(s) { return S.shapeRun(s, true).mins <= 60; }));
// Steps by week.
var st = S.shapeSteps(1, 16, NO).map(function(x) { return x.step; });
check('one step a week, every fourth week holds', JSON.stringify(st) === JSON.stringify([1,2,3,3,4,5,6,6,7,8,9,9,10,10,10,10]), st);
check('after step 10 it holds', S.shapeSteps(7, 20, NO).slice(-5).every(function(x) { return x.step === 10; }));
check('every fourth week is easier', S.shapeSteps(1, 12, NO).filter(function(x) { return x.easier; }).length === 3 && S.shapeSteps(1, 8, NO)[3].easier && S.shapeSteps(1, 8, NO)[7].easier);
var hd = S.shapeSteps(1, 4, function(w) { return w === 0; });
check('feel: a Hard week repeats its step', hd[1].step === 1 && hd[1].repeat && hd[2].step === 2, hd);
check('feel: no feel logged moves up', S.shapeSteps(4, 2, NO)[1].step === 5);
check('feel: a Hard easier week does not stack', S.shapeSteps(1, 5, function(w) { return w === 3; })[4].step === 3);
// Placement on every split.
Object.keys(SPLITS).forEach(function(k) {
  [2, 3, 4, 5].forEach(function(dpw) {
    var p = plan(0, dpw, k, 8), wk = SPLITS[k];
    var bad = p.filter(function(w) { return w.runs.some(function(r) { return S.SHAPE_HEAVY[wk[r.dow]]; }); });
    check(k + ', ' + dpw + ' days: never on a heavy legs day', !bad.length);
    var free = wk.filter(function(d) { return !S.SHAPE_HEAVY[d]; }).length;
    check(k + ', ' + dpw + ' days: ' + Math.min(dpw, free) + ' runs a week', p.every(function(w) { return w.runs.length === Math.min(dpw, free); }));
    var lng = p.filter(function(w) { return !w.easier; }).map(function(w) { return w.runs.filter(function(r) { return r.longer; }); });
    check(k + ', ' + dpw + ' days: at most one longer run, on a rest day, not before a heavy day', lng.every(function(l) { return l.length <= 1 && l.every(function(r) { return wk[r.dow] === 'rest' && !S.SHAPE_HEAVY[wk[(r.dow + 1) % 7]]; }); }));
    check(k + ', ' + dpw + ' days: no longer run in an easier week', p.filter(function(w) { return w.easier; }).every(function(w) { return !w.runs.some(function(r) { return r.longer; }); }));
  });
});
// Spread: no two in a row when it can be avoided.
var ul3 = S.shapePlace(SPLITS['upper-lower'], 3).days;
check('upper-lower, 3 days: the three rest days, Wed, Sat, Sun', JSON.stringify(ul3) === '[2,5,6]' || JSON.stringify(ul3) === '[0,2,5]', ul3);
var fb2 = S.shapePlace(SPLITS['full-body'], 2).days;
check('full-body, 2 days: rest days, not back to back', fb2.every(function(d) { return SPLITS['full-body'][d] === 'rest'; }) && fb2[1] - fb2[0] > 1, fb2);
var ar3 = S.shapePlace(SPLITS.arnold, 3).days;
check('arnold, 3 days: the rest day first, none in a row', ar3.indexOf(3) !== -1 && ar3.every(function(d, i) { return !i || d - ar3[i - 1] > 1; }), ar3);
// A split that leaves fewer rest days than runs.
var fb5 = plan(0, 5, 'full-body', 1)[0];
check('full-body, 5 days: only 4 days without heavy legs, so 4 runs', fb5.runs.length === 4 && fb5.free === 4, fb5.runs.map(function(r) { return r.dow; }));
check('full-body, 5 days: the message says so', S.shapeRunsMsg(fb5.free, 5) === 'Your lifting leaves 4 days without heavy legs, so this plan has 4 runs a week.', S.shapeRunsMsg(fb5.free, 5));
var ul4 = plan(0, 4, 'upper-lower', 1)[0];
//  Fewer runs in a row beats rest days first: Mon, Wed, Thu, Sat (one pair in a row) over Wed, Sat, Sun plus one (two pairs).
check('upper-lower, 4 days: 3 rest days, so runs also sit on upper days, with the fewest in a row', ul4.runs.length === 4 && ul4.runs.some(function(r) { return r.lift; })
  && JSON.stringify(ul4.runs.map(function(r) { return r.dow; })) === '[0,2,3,5]' && S.shapeRunsMsg(ul4.free, 4) === 'This plan has 4 runs a week.', ul4.runs.map(function(r) { return r.dow; }));
check('one run reads 1 run a week', S.shapeRunsMsg(1, 3) === 'Your lifting leaves 1 day without heavy legs, so this plan has 1 run a week.');
console.log('\n' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
