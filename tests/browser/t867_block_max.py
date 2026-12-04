"""8.67 block 2 max rule, as a user on the Block done card. The proposal is the best recent set's 5 rep equivalent
(Epley, rounded to 2.5), never below the current max, at most 5 percent above it unless edited by hand, with the
reasoning on the card. Bench max 185: 170 x 5 proposes 185, 190 x 5 proposes 190, 215 x 5 is held to 192.5.
Accepted maxes never change until START; bodyweight and timed sets never count; kg stays in 2.5 kg steps."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
BS = open(os.path.join(HERE, 'block_seed.js')).read()
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
def fresh(b, bump, kg=False, extra=None):
    ctx, pg, errs = page(b, 390, 844, seed=False, init=INIT + ("localStorage.setItem('monk_weight_unit_v1','kg');" if kg else ''))
    pg.on('dialog', lambda d: d.accept())
    pg.evaluate(BS, {'maxes': {'squat': 300, 'bench': 185, 'ohp': 60}, 'base': {'squat': 200, 'bench': 100, 'ohp': 40}, 'bump': bump})
    if extra: pg.evaluate(extra)
    pg.reload(); pg.wait_for_timeout(1500); pg.evaluate(CLOSE); go(pg, 'today'); pg.wait_for_timeout(200)
    return ctx, pg, errs
def bench(pg): return [p for p in pg.evaluate("blockProposal(sessions)") if p['key'] == 'bench'][0]
def row(pg): return pg.evaluate("[...document.querySelectorAll('.blk-row')].map(r=>r.innerText.replace(/\\n/g,' ')).filter(t=>/Bench/.test(t))[0]||''")
def bad(t): return re.search(r'NaN|undefined|[‐-―−!]| - ', t)
with sync_playwright() as p:
    b = p.chromium.launch()
    for (w, r, want, capped) in [(170, 5, 185, False), (190, 5, 190, False), (215, 5, 192.5, True)]:
        ctx, pg, errs = fresh(b, {'flat-bb-bench': [9, w, r]})
        check('%d x %d: the Block done card shows' % (w, r), pg.evaluate("!!document.getElementById('blkHead')"))
        bp = bench(pg)
        check('%d x %d: max 185 proposes %s' % (w, r, want), bp['proposed'] == want and bp['capped'] == capped, bp)
        t = row(pg)
        check('%d x %d: the card shows 185 to %s' % (w, r, want), ('185 to %s' % ('192.5' if want == 192.5 else want)) in t, t)
        check('%d x %d: the reasoning line names the set' % (w, r), ('Based on your best set, %d x %d' % (w, r)) in t, t)
        if capped: check('215 x 5: the card says the rise is held to 5 percent', 'Held to a 5 percent rise' in t, t)
        check('%d x %d: no dash, exclamation mark, NaN or undefined' % (w, r), not bad(pg.inner_text('#tbWork')), pg.inner_text('#tbWork')[:300])
        check('%d x %d: the stored max is unchanged before START' % (w, r), pg.evaluate("userMaxes.bench") == 185)
        if capped:
            pg.click('.blk-btns button:has-text("Edit maxes")'); pg.wait_for_timeout(200)
            check('Edit maxes starts from the capped proposal', pg.input_value('#blk-in-bench') == '192.5', pg.input_value('#blk-in-bench'))
            pg.fill('#blk-in-bench', '210'); pg.wait_for_timeout(150)
            check('a hand edit can go past the cap', pg.evaluate("blockFinal().bench") == 210)
            pg.click('.blk-go'); pg.wait_for_timeout(600)
            check('START applies the hand edit', pg.evaluate("userMaxes.bench") == 210 and pg.evaluate("currentTrainWeek") == 0, pg.evaluate("userMaxes"))
            pg.reload(); pg.wait_for_timeout(1300)
            check('after reload the accepted max stays', pg.evaluate("userMaxes.bench") == 210)
        check('%d x %d: no page errors' % (w, r), not errs, errs[:2]); ctx.close()
    # Bodyweight and timed entries never count.
    ctx, pg, errs = fresh(b, {'flat-bb-bench': [9, 300, 5]}, extra="(()=>{const s=JSON.parse(localStorage.monk_sessions_v1);s['flat-bb-bench'].filter(e=>e.week===9).forEach(e=>e.lt='bodyweight');localStorage.monk_sessions_v1=JSON.stringify(s)})()")
    bp = bench(pg)
    check('a bodyweight entry never drives the proposal', not bp['from'] or bp['from']['w'] != 300, bp)
    ctx.close()
    ctx, pg, errs = fresh(b, {'flat-bb-bench': [9, 190, 5]}, kg=True)
    v = pg.evaluate("wNum(blockFinal().bench)")
    check('kg: the proposal is a whole 2.5 kg step', abs(v / 2.5 - round(v / 2.5)) < 1e-9, v)
    ctx.close()
    b.close()
done()
