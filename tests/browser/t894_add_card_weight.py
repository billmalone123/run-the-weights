"""8.94: Add exercise at the bottom of a workout adds an empty lift card and opens the swap search, with a few
recommended lifts and nothing picked for you; closing with no pick removes the card; a pick (or your own lift) joins
the day and survives a reload. The weight on the Lift card is the one effectiveTarget gives, the same number Notes and
details shows, with Last N in small text under it; no history leaves it blank. Normal, down and easy weeks, a swapped
lift, a first time lift, back after 14 days off. Editing the box logs nothing until Log set."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
#  Every lift: weeks 1 to 8 at 70, 75, 80, 65, 85, 90, 95, 80 when logged (as t844).
SEEDJS = """(a) => {
  setSplit('upper-lower');
  const ids = [];
  activeSplit().week.forEach(d => { if (d !== 'rest' && !(SPLIT_DAYS[d] || {}).rest) splitDayExercises(d).forEach(ex => { if (ids.indexOf(ex.id) === -1) ids.push(ex.id); }); });
  const W = [70, 75, 80, 65, 85, 90, 95, 80], s = {};
  ids.forEach((id) => {
    s[id] = [];
    for (let w = 0; w < a.logged; w++) {
      const dd = new Date(2026, 10, 17 - (a.cur - w) * 7 - (a.away || 0)), wt = W[w];
      const d = dd.getFullYear() + '-' + String(dd.getMonth() + 1).padStart(2, '0') + '-' + String(dd.getDate()).padStart(2, '0');
      s[id].push({ d, week: w, weight: wt, reps: 8, s1: { w: wt, r: 8 }, s2: { w: wt, r: 8 }, failure: null, variant: activeVariant(EX_BY_ID[id]) });
    }
  });
  localStorage.setItem('monk_sessions_v1', JSON.stringify(s));
  localStorage.setItem('monk_mode_train_week_v1', String(a.cur));
  return ids;
}"""
#  For every weighted lift on the day: the card, the box, the Notes and details number and the target, plus Last.
ALL = """() => paList(PA.day).filter(ex => logTypeOf(ex) === 'weighted' && !weightOptional(ex)).map(ex => {
  PA.ex = ex.id; PA.slot = null; PA.key = null; renderPlanActive();
  const t = effectiveTarget(ex, getHistory(ex.id)), pr = movementPrevEntry(getHistory(ex.id), currentTrainWeek, ex);
  const det = simpleTargetText(ex, t, pr), m = det.match(/<strong>([\\d.]+)/), box = (document.getElementById('paW') || {}).value;
  const last = document.getElementById('paLast');
  return { id: ex.id, target: t.weight > 0 ? wNum(t.weight) : null, card: PA.wLb > 0 ? wNum(PA.wLb) : null,
    box: box ? +box : null, detail: m ? +m[1] : null, last: last ? last.textContent : null };
})"""
def agree(rows): return all(r['target'] == r['card'] == r['box'] == r['detail'] for r in rows)
def load(b, cur, logged, away=0):
    ctx, pg, errs = page(b, w=390, h=844, seed=False)
    pg.evaluate(SEEDJS, {'cur': cur, 'logged': logged, 'away': away}); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("setRunning(true);document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    go(pg, 'training'); pg.wait_for_timeout(600)
    return ctx, pg, errs
with sync_playwright() as p:
    b = p.chromium.launch()
    # Normal week 7: 90 plus 3 percent is 95 on the card and in Notes and details, Last 90 under it.
    ctx, pg, errs = load(b, 6, 6)
    rows = pg.evaluate(ALL)
    check('normal week: card, box, Notes and details and target agree on every lift', agree(rows), rows[:2])
    check('normal week: the card says 95, Last 90 under it', all(r['card'] == 95 and r['last'] == 'Last 90' for r in rows), rows[:2])
    check('normal week: no Plan line any more', pg.evaluate("!document.getElementById('paPlan')"))
    ex0 = rows[0]['id']
    pg.evaluate("(id) => { PA.ex = id; PA.slot = null; PA.key = null; renderPlanActive(); }", ex0)
    pos = pg.evaluate("(() => { const w = document.getElementById('paW').getBoundingClientRect(), l = document.getElementById('paLast').getBoundingClientRect(); return [l.top >= w.bottom - 1, parseFloat(getComputedStyle(document.getElementById('paLast')).fontSize)]; })()")
    check('Last 90 sits under the big number in small text', pos[0] and pos[1] <= 15, pos)
    # Editing the number logs nothing until the set is checked off.
    before = pg.evaluate("(id) => JSON.stringify(sessions[id])", ex0)
    pg.fill('#paW', '100'); pg.dispatch_event('#paW', 'change'); pg.wait_for_timeout(200)
    check('an edited weight is kept on the card', pg.evaluate("PA.wLb") == 100, pg.evaluate("PA.wLb"))
    check('editing the weight logs nothing', pg.evaluate("(id) => JSON.stringify(sessions[id])", ex0) == before)
    pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    check('Log set saves the edited weight', pg.evaluate("(id) => getHistory(id).some(e => e.week === currentTrainWeek && e.s1 && e.s1.w === 100)", ex0))
    check('no page errors (normal week)', not errs, errs); ctx.close()
    # Down week 8: 95 less 15 percent is 80, Last stays the real 95.
    ctx, pg, errs = load(b, 7, 7)
    rows = pg.evaluate(ALL)
    check('down week: every place agrees on 80, Last 95', agree(rows) and all(r['card'] == 80 and r['last'] == 'Last 95' for r in rows), rows[:2])
    ctx.close()
    # Easy week mode (anchor lifts at about 72.5 percent of the max): the card still matches Notes and details.
    ctx, pg, errs = load(b, 6, 6)
    pg.evaluate("userMaxes.bench = 200; userMaxes.squat = 250; userMaxes.ohp = 120; toggleMaintenanceMode()"); pg.wait_for_timeout(300)
    for d in pg.evaluate("splitDayIds()"):
        pg.evaluate("(d) => { PA.day = null; switchDay && switchDay(d); }", d); pg.wait_for_timeout(200)
        rows = pg.evaluate(ALL)
        check('easy week mode, ' + d + ': card and Notes and details agree', agree(rows), rows[:2])
    ctx.close()
    # A swapped lift with no history of its own: one weight or blank everywhere, never the old lift's 95.
    ctx, pg, errs = load(b, 6, 6)
    sw = pg.evaluate("""() => { const ex = EX_BY_ID[PA.ex], o = swapOptions(ex), n = (o.curated.concat(o.more)).filter(x => x !== ex.name && !getHistory((EX_BY_NAME[normName(x)] || {}).id || '').length)[0];
        _swapEx = ex.id; _swapPick = n; applySwap('today'); PA.key = null; renderPlanActive(); return [ex.id, n]; }""")
    one = [r for r in pg.evaluate(ALL) if r['id'] == sw[0]]
    check('swapped lift: card, box, detail and target agree and are not 95', one and agree(one) and one[0]['card'] != 95, [sw, one])
    ctx.close()
    # First time lift: blank box, no Last line, no number in Notes and details.
    ctx, pg, errs = load(b, 0, 0)
    rows = pg.evaluate(ALL)
    check('first time lift: the weight box is blank on every lift', rows and all(r['card'] is None and r['box'] is None for r in rows), rows[:3])
    check('first time lift: no Last line and no number in Notes and details', all(r['last'] is None and r['detail'] is None and r['target'] is None for r in rows), rows[:3])
    check('first time lift: the box shows no 0 either', pg.evaluate("!(document.getElementById('paW') || {}).placeholder"))
    # With maxes entered, bench, squat and OHP start at max times the plan's percentage (your own number, not a guess),
    # the same in both places; every other first time lift stays blank.
    pg.evaluate("userMaxes.bench = 200; userMaxes.squat = 250; userMaxes.ohp = 120")
    anchors = pg.evaluate("['flat-bb-bench','bb-squat','seated-ohp'].map(id => { const ex = EX_BY_ID[id], t = effectiveTarget(ex, getHistory(id)); return [t.weight, roundToNearestFive(userMaxes[ex.maxKey] * ex.maxPct), /<strong>/.test(simpleTargetText(ex, t, null))]; })")
    check('first time with maxes: bench, squat and OHP start at max times percentage', all(a[0] == a[1] and a[0] > 0 and a[2] for a in anchors), anchors)
    rows = pg.evaluate(ALL)
    check('first time with maxes: card and Notes and details agree on every lift', agree(rows), rows[:3])
    check('first time with maxes: every other lift stays blank', all(r['card'] is None for r in rows if r['id'] not in ('flat-bb-bench', 'bb-squat', 'seated-ohp')), rows[:3])
    ctx.close()
    # Back after 14 days off, lighter week chosen: about 10 percent under 95 is 85, the same in both places.
    ctx, pg, errs = load(b, 6, 6, away=15)
    pg.evaluate("gapChoose('yes')"); pg.wait_for_timeout(300); go(pg, 'training'); pg.wait_for_timeout(400)
    rows = pg.evaluate(ALL)
    check('back after 14 days: every place agrees on 85, Last 90', agree(rows) and all(r['card'] == 85 and r['last'] == 'Last 90' for r in rows), rows[:2])
    ctx.close()
    # Add exercise: an empty card, the swap search, recommendations, no pick made for you.
    ctx, pg, errs = load(b, 6, 6)
    d = pg.evaluate("PA.day"); n0 = pg.evaluate("paList(PA.day).length")
    stored0 = pg.evaluate("localStorage.getItem('monk_sessions_v1')")
    pg.click('#addex-btn-' + d); pg.wait_for_timeout(300)
    check('Add exercise adds an empty lift card like the others', pg.evaluate("(() => { const c = document.getElementById('addExCard'); return !!c && c.classList.contains('pa-lift-done') && c.offsetHeight >= 60; })()"))
    check('the swap sheet opens right away, titled Add exercise, with its search', pg.evaluate("swapSheet.style.display === 'flex' && swapSheetTitle.textContent === 'Add exercise' && !!document.getElementById('swapFind')"))
    check('no old inline form', pg.evaluate("!document.querySelector('.add-ex-form') && !document.getElementById('addex-name-' + PA.day)"))
    top = pg.evaluate("[...document.querySelectorAll('#swapSheetTop .swap-row')].map(x => x.dataset.name)")
    have = pg.evaluate("paList(PA.day).map(x => normName(activeVariant(x)))")
    check('a few recommended lifts at the top, none already on the day', 2 <= len(top) <= 4 and not any(pg.evaluate("(n) => normName(n)", t) in have for t in top), top)
    check('nothing is selected for you', pg.evaluate("_swapPick === null && !document.querySelector('#swapSheet .swap-row.on') && swapSheetChoice.style.display === 'none'"))
    check('Create your own lift is offered', pg.evaluate("!!document.querySelector('#swapFindRes .own-top')"))
    txt = pg.evaluate("document.getElementById('swapSheet').innerText")
    check('no dashes in the sheet', not re.search('[–—]| - ', txt), txt[:200])
    pg.click('#swapSheet .settings-cancel-btn'); pg.wait_for_timeout(200)
    check('Close with no pick removes the empty card and adds nothing', pg.evaluate("!document.getElementById('addExCard')") and pg.evaluate("paList(PA.day).length") == n0)
    # The swap sheet still swaps afterwards.
    pg.evaluate("openSwapSheet(PA.ex)"); pg.wait_for_timeout(200)
    check('the swap sheet is back to Swap this exercise', pg.evaluate("swapSheetTitle.textContent === 'Swap this exercise' && swapSeeAll.style.display !== 'none'"))
    pg.evaluate("closeSwapSheet()")
    # Search and pick.
    pg.click('#addex-btn-' + d); pg.wait_for_timeout(200)
    pg.fill('#swapFind', 'farmer'); pg.wait_for_timeout(200)
    pick = pg.evaluate("document.querySelector('#swapFindRes .swap-row').dataset.name")
    pg.click('#swapFindRes .swap-row'); pg.wait_for_timeout(400)
    check('a search pick joins the day as the open card', pg.evaluate("paList(PA.day).length") == n0 + 1 and pg.evaluate("activeVariant(EX_BY_ID[PA.ex])") == pg.evaluate("(n) => (EX_BY_NAME[normName(n)] || {}).name", pick), pick)
    check('the empty card is gone after a pick', pg.evaluate("!document.getElementById('addExCard') && swapSheet.style.display === 'none'"))
    # Your own lift.
    pg.click('#addex-btn-' + d); pg.wait_for_timeout(200)
    pg.fill('#swapFind', 'Zercher Hold Test'); pg.wait_for_timeout(200)
    pg.click('#swapFindAdd'); pg.wait_for_timeout(400)
    check('your own lift joins the day', pg.evaluate("paList(PA.day).some(x => activeVariant(x) === 'Zercher Hold Test')"))
    check('adding lifts leaves logged workouts as they were', pg.evaluate("localStorage.getItem('monk_sessions_v1')") == stored0)
    # Reload.
    pg.reload(); pg.wait_for_timeout(1500); go(pg, 'training'); pg.wait_for_timeout(500)
    names = pg.evaluate("paList(PA.day).map(x => activeVariant(x))")
    check('after a reload both added lifts are still on the day', len(names) == n0 + 2 and 'Zercher Hold Test' in names, names[-3:])
    check('no empty card after a reload', pg.evaluate("!document.getElementById('addExCard')"))
    check('no page errors (add exercise)', not errs, errs); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
