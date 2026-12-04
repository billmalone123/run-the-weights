"""8.73 Undo survives a reload. As a user on Thursday Nov 19 2026 (upper lower, Upper B): log a set, DONE, close the
roundup: the Undo toast shows. Reload within 10 seconds: it still shows, and Undo opens the workout again. DONE again,
reload, let 10 seconds pass: the toast goes, nothing is offered after another reload, and the day stays done."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
DONE = "(()=>{const r=weekRangeKeys(currentTrainWeek);return dayDoneOn('upper-b',currentTrainWeek,r[0],r[1])})()"
def toast(pg): return pg.evaluate("(()=>{const t=document.getElementById('finUndo');return !!t&&t.style.display!=='none'&&/Undo/.test(t.innerText)})()")
def reload(pg): pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
def finish(pg):
    go(pg, 'training'); pg.evaluate("switchDay('upper-b')"); pg.wait_for_timeout(300)
    pg.click('#paDoneBtn'); pg.wait_for_timeout(400); pg.click('#finSheet .fin-done'); pg.wait_for_timeout(300)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, seed=False)
    pg.evaluate("setSplit('upper-lower')"); reload(pg)
    pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(500)
    if not pg.evaluate("PA.wLb>0"): pg.fill('#paW', '50'); pg.dispatch_event('#paW', 'change')
    pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    sets0 = pg.evaluate("localStorage.monk_sessions_v1")
    finish(pg)
    check('after DONE the Undo toast shows and the day is done', toast(pg) and pg.evaluate(DONE))
    pg.clock.run_for(3000); reload(pg)
    check('reload 3 seconds later: the Undo toast still shows', toast(pg))
    pg.click('#finUndo .swap-undo'); pg.wait_for_timeout(300)
    check('Undo after the reload opens the workout again', not pg.evaluate(DONE) and not toast(pg))
    check('Undo never touches the sets', pg.evaluate("localStorage.monk_sessions_v1") == sets0)
    reload(pg)
    check('after Undo and a reload nothing is offered and the day stays open', not toast(pg) and not pg.evaluate(DONE))
    finish(pg)
    check('DONE again: toast and done', toast(pg) and pg.evaluate(DONE))
    pg.clock.run_for(2000); reload(pg)
    check('reloaded inside the 10 seconds: toast shows', toast(pg))
    pg.clock.run_for(9000); pg.wait_for_timeout(200)
    check('past 10 seconds: the toast is gone', not toast(pg))
    reload(pg)
    check('reload after it expired: nothing is offered, the day stays done', not toast(pg) and pg.evaluate(DONE) and pg.evaluate("localStorage.getItem('monk_fin_undo_v1')") is None)
    # A stale record from long ago never shows.
    pg.evaluate("localStorage.setItem('monk_fin_undo_v1',JSON.stringify({prev:{'2026-11-19|upper-b':null},until:Date.now()-1}))"); reload(pg)
    check('an expired record is ignored and cleared', not toast(pg) and pg.evaluate(DONE) and pg.evaluate("localStorage.getItem('monk_fin_undo_v1')") is None)
    check('no page errors', not errs, errs[:2])
    b.close()
done()
