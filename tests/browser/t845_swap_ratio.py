"""8.45 item 3: a swap never copies the weight. Own history first; else the slot lift's prescribed weight this week times a fixed ratio, rounded to 5 lb or 2.5 kg, with Estimated from; else blank with No history for this lift. Both directions, kg, easy weeks, double swaps, swap back, Short. Nothing is written to sets or maxes."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
SEEDJS = """(a) => {
  setSplit('upper-lower');
  const ids = [];
  activeSplit().week.forEach(d => { if (d !== 'rest' && !(SPLIT_DAYS[d] || {}).rest) splitDayExercises(d).forEach(ex => { if (ids.indexOf(ex.id) === -1) ids.push(ex.id); }); });
  const W = [70, 75, 80, 65, 85, 90, 95, 80], s = {};
  ids.forEach((id) => {
    s[id] = [];
    for (let w = 0; w < a.cur; w++) {
      const dd = new Date(2026, 10, 17 - (a.cur - w) * 7), wt = W[w] + (id === 'incline-bb-bench' ? -20 : 0);
      const d = dd.getFullYear() + '-' + String(dd.getMonth() + 1).padStart(2, '0') + '-' + String(dd.getDate()).padStart(2, '0');
      s[id].push({ d, week: w, weight: wt, reps: 8, s1: { w: wt, r: 8 }, s2: { w: wt, r: 8 }, failure: null, variant: activeVariant(EX_BY_ID[id]) });
    }
  });
  localStorage.setItem('monk_sessions_v1', JSON.stringify(s));
  localStorage.setItem('monk_mode_train_week_v1', String(a.cur));
  localStorage.setItem('monk_mode_maxes_v1', JSON.stringify({ bench: 185, squat: 225, ohp: 115 }));
  if (a.kg) localStorage.setItem('monk_weight_unit_v1', 'kg');
}"""
SWAP = """(a) => { _swapEx = a.id; _swapPick = a.name; applySwap(a.keep ? 'keep' : 'today'); PA.key = null; try { renderPlanActive(); } catch(e) {} return activeVariant(EX_BY_ID[a.id]); }"""
TGT = "(id) => { const ex = EX_BY_ID[id], t = effectiveTarget(ex, getHistory(id)); return { w: t.weight, mode: t.mode, msg: t.msg, shown: t.weight > 0 ? wNum(t.weight) : null }; }"
#  The slot lift's own prescription, read the way swapEstimate reads it.
SRC = "(id) => { const ex = EX_BY_ID[id]; _asVariant = { id: id, name: ex.name }; try { return effectiveTarget(ex, getHistory(id)).weight; } finally { _asVariant = null; } }"
#  Open the Lift card on the day that holds the bench slot, on bench.
BENCHDAY = "(()=>{const d=splitDayIds().filter(d=>splitDayExercises(d).some(x=>x.id==='flat-bb-bench'))[0];localStorage.setItem(LAST_DAY_KEY,d);PA.day=null;renderPlanActive();PA.ex='flat-bb-bench';PA.slot=null;PA.key=null;renderPlanActive();return PA.ex})()"
def load(b, cur, kg=False):
    ctx, pg, errs = page(b, w=390, h=844, seed=False)
    pg.evaluate(SEEDJS, {'cur': cur, 'kg': kg}); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("setRunning(true);document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    go(pg, 'training'); pg.wait_for_timeout(500)
    return ctx, pg, errs
def est(pg, src_lb, r):
    return pg.evaluate("(a) => roundLoad(a[0] * a[1])", [src_lb, r])
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = load(b, 6)
    before = pg.evaluate("localStorage.getItem('monk_sessions_v1')"); maxes = pg.evaluate("JSON.stringify(userMaxes)")
    bench = pg.evaluate(SRC, 'flat-bb-bench')
    check('bench prescribes 95 on week 7', bench == 95, bench)
    # 1. Own history wins: Incline Barbell Bench is logged in its own slot.
    pg.evaluate(SWAP, {'id': 'flat-bb-bench', 'name': 'Incline Barbell Bench Press'})
    t = pg.evaluate(TGT, 'flat-bb-bench')
    check('swap to a lift with history uses its own carryover (75 plus 3 percent)', t['w'] == pg.evaluate("roundLoad(70*1.03)") and t['mode'] == 'plan', t)
    # 2. Ratio: close grip, no history.
    pg.evaluate(SWAP, {'id': 'flat-bb-bench', 'name': 'Close-Grip Bench Press'})
    t = pg.evaluate(TGT, 'flat-bb-bench')
    check('close grip is bench times 0.85, rounded to 5', t['w'] == est(pg, 95, 0.85) == 80, t)
    check('the estimate says where it came from', t['msg'] == 'Estimated from Flat Barbell Bench Press. Adjust if it feels off.', t['msg'])
    pg.evaluate(BENCHDAY)
    sub = pg.evaluate("(document.querySelector('#planActive .pa-sub')||{}).textContent||''")
    check('the Lift card shows the estimate line', 'Estimated from Flat Barbell Bench Press' in sub, sub)
    check('the Lift card prefills the estimate', pg.evaluate("PA.wLb") == 80, pg.evaluate("PA.wLb"))
    # 3. Double swap: dumbbell bench is estimated from bench, not from close grip.
    pg.evaluate(SWAP, {'id': 'flat-bb-bench', 'name': 'Dumbbell Bench Press'})
    t = pg.evaluate(TGT, 'flat-bb-bench')
    check('double swap: dumbbell bench per hand is bench times 0.37', t['w'] == est(pg, 95, 0.37) == 35, t)
    # 4. No ratio: machine and floor press stay blank.
    for n in ['Smith Machine Bench Press', 'Floor Press', 'Machine Chest Press']:
        pg.evaluate(SWAP, {'id': 'flat-bb-bench', 'name': n})
        t = pg.evaluate(TGT, 'flat-bb-bench')
        hist = pg.evaluate("(n)=>getHistory('flat-bb-bench').concat(movementEntries(EX_BY_ID['flat-bb-bench']).map(x=>x.e)).some(e=>entryVariant(e,EX_BY_ID['flat-bb-bench'])===n)", n)
        if not hist:
            check('%s: blank, No history for this lift' % n, t['w'] is None and t['msg'] == 'No history for this lift. Pick a starting weight.', t)
    # 5. Swap back: bench's own weight.
    pg.evaluate(SWAP, {'id': 'flat-bb-bench', 'name': 'Flat Barbell Bench Press'})
    t = pg.evaluate(TGT, 'flat-bb-bench')
    check('swap back returns bench to its own 95', t['w'] == 95 and t['mode'] == 'plan', t)
    # 6. Squat to front squat, and the reverse ratio.
    pg.evaluate(SWAP, {'id': 'bb-squat', 'name': 'Front Squat'})
    t = pg.evaluate(TGT, 'bb-squat')
    check('front squat is squat times 0.80', t['w'] == est(pg, pg.evaluate(SRC, 'bb-squat'), 0.80), t)
    r = pg.evaluate("[swapRatio('front-squat','bb-squat'), swapRatio('rdl','deadlift'), swapRatio('flat-bb-bench','machine-chest-press'), swapRatio('flat-bb-bench','standing-ohp'), swapRatio('deadlift','rdl')]")
    check('ratios work both ways, none for machines', abs(r[0] - 1.25) < 1e-9 and abs(r[1] - 1 / 0.7) < 1e-9 and r[2] is None and r[3] == 0.65 and r[4] == 0.70, r)
    # 7. Nothing written.
    pg.wait_for_timeout(1500)
    check('swaps wrote nothing to sets', pg.evaluate("localStorage.getItem('monk_sessions_v1')") == before)
    check('swaps never change the maxes', pg.evaluate("JSON.stringify(userMaxes)") == maxes)
    # 8. Short keeps the estimate.
    pg.evaluate(SWAP, {'id': 'flat-bb-bench', 'name': 'Close-Grip Bench Press'})
    D = pg.evaluate("finDayOf ? (paList(PA.day).some(x=>x.id==='flat-bb-bench') ? PA.day : null) : null")
    days = pg.evaluate("activeSplit().week.filter(d=>d!=='rest'&&splitDayExercises(d).some(x=>x.id==='flat-bb-bench'))")
    pg.evaluate("(d)=>setSessionLength(d,'short')", days[0]); pg.wait_for_timeout(300)
    t = pg.evaluate(TGT, 'flat-bb-bench')
    check('Short day: same estimate', t['w'] == 80, t)
    check('no page errors', not errs, errs); ctx.close()
    # 9. Easy week: the estimate comes from the easy week prescription.
    ctx, pg, errs = load(b, 7)
    pg.evaluate(SWAP, {'id': 'flat-bb-bench', 'name': 'Close-Grip Bench Press'})
    t = pg.evaluate(TGT, 'flat-bb-bench')
    check('easy week: bench 80, close grip 80 times 0.85 is 70', pg.evaluate(SRC, 'flat-bb-bench') == 80 and t['w'] == 70, t)
    check('easy week: the tag shows with the estimate', 'ew-tag' in pg.evaluate("simpleTargetText(EX_BY_ID['flat-bb-bench'], effectiveTarget(EX_BY_ID['flat-bb-bench'], getHistory('flat-bb-bench')), null)"))
    ctx.close()
    # 10. kg: 2.5 kg steps.
    ctx, pg, errs = load(b, 6, kg=True)
    pg.evaluate(SWAP, {'id': 'flat-bb-bench', 'name': 'Close-Grip Bench Press'})
    t = pg.evaluate(TGT, 'flat-bb-bench')
    src = pg.evaluate(SRC, 'flat-bb-bench')
    check('kg: estimate on a 2.5 kg step from the kg prescription', abs(t['shown'] / 2.5 - round(t['shown'] / 2.5)) < 1e-6 and t['w'] == est(pg, src, 0.85), [src, t])
    # 11. A logged set ends the estimate.
    pg.evaluate(BENCHDAY); pg.evaluate("PA.slot='s1';PA.key=null;renderPlanActive();paLog()"); pg.wait_for_timeout(500)
    t = pg.evaluate(TGT, 'flat-bb-bench')
    check('after the first logged set, no estimate line', t['mode'] != 'estimate', t)
    check('no page errors', not errs, errs)
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
