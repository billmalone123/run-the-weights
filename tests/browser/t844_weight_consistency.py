"""8.44 item 2: one prescribed weight per lift per week. effectiveTarget() is the source; the Lift card, its set rows, the detail line and Short all agree. Easy weeks (4, 8, 12) are 15 percent lighter with an Easy week tag; week 9 builds on week 7, not on the easy week. Last time stays the real logged set. kg, a swapped lift, a lift with no history. Block max proposals skip easy weeks."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
#  Every lift: week 6 (index 5) at 90, week 7 (index 6) at 95, week 8 (index 7) at 80 when logged. Dates follow the plan weeks.
SEEDJS = """(a) => {
  setSplit('upper-lower');
  const ids = [];
  activeSplit().week.forEach(d => { if (d !== 'rest' && !(SPLIT_DAYS[d] || {}).rest) splitDayExercises(d).forEach(ex => { if (ids.indexOf(ex.id) === -1) ids.push(ex.id); }); });
  const W = [70, 75, 80, 65, 85, 90, 95, 80], s = {};
  ids.forEach((id) => {
    s[id] = [];
    for (let w = 0; w < a.logged; w++) {
      const dd = new Date(2026, 10, 17 - (a.cur - w) * 7), wt = W[w];
      const d = dd.getFullYear() + '-' + String(dd.getMonth() + 1).padStart(2, '0') + '-' + String(dd.getDate()).padStart(2, '0');
      s[id].push({ d, week: w, weight: wt, reps: 8, s1: { w: wt, r: 8 }, s2: { w: wt, r: 8 }, failure: null, variant: activeVariant(EX_BY_ID[id]) });
    }
  });
  localStorage.setItem('monk_sessions_v1', JSON.stringify(s));
  localStorage.setItem('monk_mode_train_week_v1', String(a.cur));
  if (a.kg) localStorage.setItem('monk_weight_unit_v1', 'kg');
  return ids;
}"""
#  Every weight the Lift screen shows for the current lift, in the display unit.
ALLW = """() => {
  const ex = EX_BY_ID[PA.ex], t = effectiveTarget(ex, getHistory(ex.id));
  const num = s => { const m = String(s || '').match(/(\\d+(?:\\.\\d+)?)/); return m ? +m[1] : null; };
  const det = simpleTargetText(ex, t, movementPrevEntry(getHistory(ex.id), currentTrainWeek, ex));
  const nxt = document.querySelector('#planActive .pa-set.next .r');
  return { target: wNum(t.weight), card: wNum(PA.wLb), box: num((document.getElementById('paW') || {}).value),
    detail: num((det.match(/<strong>([^<]+)/) || [])[1]), row: wNum(+(document.getElementById('s1w-' + ex.id) || {}).value),
    aim: wNum(+(document.getElementById('w-' + ex.id) || {}).value), next: nxt ? num(nxt.textContent) : null };
}"""
def same(d): return len(set(v for v in d.values() if v is not None)) == 1
def load(b, cur, logged, kg=False):
    ctx, pg, errs = page(b, w=390, h=844, seed=False)
    pg.evaluate(SEEDJS, {'cur': cur, 'logged': logged, 'kg': kg}); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("setRunning(true);document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    go(pg, 'training'); pg.wait_for_timeout(600)
    return ctx, pg, errs
def tags(pg): return pg.evaluate("document.querySelectorAll('#planActive .ew-tag').length")
with sync_playwright() as p:
    b = p.chromium.launch()
    # Week 7: 90 plus 3 percent, 95.
    ctx, pg, errs = load(b, 6, 6)
    w = pg.evaluate(ALLW)
    #  8.94 (asked for): the card is the weight to lift today, 95, the same as every other place, with Last 90 under it.
    check('week 7 prescribes 95 everywhere (card, box, next row, detail, set row, aim)', same(w) and w['card'] == 95, w)
    last = pg.evaluate("(document.getElementById('paLast') || {}).textContent || ''")
    check('week 7 card shows Last 90 under the weight', last == 'Last 90', last)
    check('week 7 has no Easy week tag', tags(pg) == 0)
    check('week 7 Last line is at least 14 px', pg.evaluate("parseFloat(getComputedStyle(document.getElementById('paLast')).fontSize)") >= 14)
    ctx.close()
    # Week 8: easy, 95 less 15 percent is 80.75, so 80.
    ctx, pg, errs = load(b, 7, 7)
    w = pg.evaluate(ALLW)
    check('week 8 prescribes 80 everywhere (card, box, next row, detail, set row, aim)', same(w) and w['card'] == 80, w)
    check('week 8 (easy) shows no Plan line, the card is the plan', pg.evaluate("!document.getElementById('paPlan')"))
    check('week 8 shows the Easy week tag on the card and the next set', tags(pg) >= 2, tags(pg))
    check('week 8 detail line carries the tag', 'ew-tag' in pg.evaluate("simpleTargetText(EX_BY_ID[PA.ex],effectiveTarget(EX_BY_ID[PA.ex],getHistory(PA.ex)),null)"))
    sub = pg.evaluate("document.querySelector('#planActive .pa-sub').textContent")
    check('Last time stays the real logged set, 95', 'Last time 95' in sub, sub)
    txt = pg.evaluate("document.getElementById('planActive').innerText + effectiveTarget(EX_BY_ID[PA.ex],getHistory(PA.ex)).msg")
    check('no dashes or exclamation marks in the card or the target line', not re.search('[–—!]| - ', txt), txt[-160:])
    # Short keeps the same weight.
    D = pg.evaluate("PA.day"); pg.evaluate("setSessionLength('%s','short')" % D); pg.wait_for_timeout(500)
    w2 = pg.evaluate(ALLW)
    check('Short shows the same 80', same(w2) and w2['card'] == 80, w2)
    # Every lift on the day agrees with its own target.
    ok = pg.evaluate("""() => paList(PA.day).every(ex => { PA.ex = ex.id; PA.slot = null; PA.key = null; renderPlanActive();
        return PA.wLb === effectiveTarget(ex, getHistory(ex.id)).weight; })""")
    check('every lift on the day: the card weight equals its target', ok)
    check('no page errors', not errs, errs); ctx.close()
    # Week 9: built on week 7 (95) plus 3 percent, never on the easy week's 80.
    ctx, pg, errs = load(b, 8, 8)
    w = pg.evaluate(ALLW)
    check('week 9 prescribes 100 (95 plus 3 percent, rounded to 5) everywhere', same(w) and w['card'] == 100, w)
    check('week 9 (after an easy week) shows no Plan line', pg.evaluate("!document.getElementById('paPlan')"))
    check('week 9 has no Easy week tag', tags(pg) == 0)
    ctx.close()
    # kg: rounded to 2.5 kg, and all places agree.
    ctx, pg, errs = load(b, 7, 7, kg=True)
    w = pg.evaluate(ALLW)
    check('kg week 8: all places agree on a 2.5 kg step', same(w) and abs(w['card'] / 2.5 - round(w['card'] / 2.5)) < 1e-6, w)
    check('kg week 8: about 36 kg (80.75 lb)', w['card'] in (35.0, 37.5), w)
    ctx.close()
    ctx, pg, errs = load(b, 8, 8, kg=True)
    w = pg.evaluate(ALLW)
    check('kg week 9: 43.1 kg plus 3 percent is 45 kg everywhere', same(w) and w['card'] == 45, w)
    ctx.close()
    # A swapped lift with no history of its own never takes the old lift's weight.
    ctx, pg, errs = load(b, 7, 7)
    sw = pg.evaluate("""() => { const ex = EX_BY_ID[PA.ex], o = swapOptions(ex), n = (o.curated.concat(o.more)).filter(x => x !== ex.name && !getHistory((EX_BY_NAME[normName(x)] || {}).id || '').length)[0];
        _swapEx = ex.id; _swapPick = n; applySwap('today'); PA.key = null; renderPlanActive(); return n; }""")
    w = pg.evaluate(ALLW)
    #  Item 3: a swap with no history and no ratio starts blank (No history for this lift), so the card, box,
    #  set row and aim agree on blank or on one estimate; the next row then shows only the rep range.
    #  8.71: a blank weight box reads as empty, not 0.
    check('a swapped lift shows one weight, its own start, not 80 or 95', w['card'] == (w['box'] or 0) == w['row'] == w['aim'] and w['card'] not in (80, 95) and (w['card'] == 0 or same(w)), [sw, w])
    ctx.close()
    # A lift with no history at all: card and target agree.
    ctx, pg, errs = load(b, 0, 0)
    w = pg.evaluate(ALLW)
    #  8.94 (asked for): no history, no number. The box, the detail and the target are blank, set rows and aim empty.
    check('a lift with no history: blank everywhere, no guessed weight', w['card'] == 0 and w['box'] is None and w['detail'] is None and not w['target'] and not w['row'] and not w['aim'], w)
    ctx.close()
    # Block proposal: an easy week set never counts as the best week.
    ctx, pg, errs = load(b, 9, 8)
    r = pg.evaluate("""() => { const src = JSON.parse(JSON.stringify(sessions)), id = BLOCK_MAIN.bench;
        src[id] = [{ d: '2026-11-17', week: 7, weight: 400, reps: 8, s1: { w: 400, r: 8 }, failure: null, variant: EX_BY_ID[id].name },
                   { d: '2026-11-24', week: 8, weight: 100, reps: 8, s1: { w: 100, r: 8 }, failure: null, variant: EX_BY_ID[id].name }];
        const b = blockProposal(src).filter(x => x.key === 'bench')[0]; return b && b.from ? b.from.week : null; }""")
    check('block max proposal skips the easy week 8 set', r == 8, r)
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
