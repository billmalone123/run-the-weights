"""8.71 empty lift start. As a user on Thursday Nov 19 2026 (upper lower, Upper B). A never logged library lift (8.56
library: Cable Preacher Curl, which has no starting weight) added through Change workout says No weight yet. Start light and add weight each set,
with nothing filled in. After a biceps lift is logged, it adds one reference line: Your Incline Dumbbell Curl: 30 lbs.
Logging a set on it and reloading replaces the empty state with the usual Last time line."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
LIB = 'mx-cable-preacher-curl'
def bad(t): return re.search(r'NaN|undefined|[‐-―−!]| - ', t)
def open_lift(pg, id):
    go(pg, 'training'); pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(500)
    pg.evaluate("""(id)=>{if(PA.ex===id)return;const b=[...document.querySelectorAll('#planActive .pa-lift-done')].find(x=>(x.getAttribute('onclick')||'').includes("'"+id+"'"));if(b)b.click()}""", id)
    pg.wait_for_timeout(300)
def empty(pg): return pg.evaluate("(document.getElementById('paEmpty')||{}).innerText||''")
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, seed=False)
    pg.evaluate("setSplit('upper-lower')"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    check('the lift is a library lift that was never logged', pg.evaluate("(id)=>!!EX_BY_ID[id]&&!(sessions[id]||[]).length", LIB))
    go(pg, 'today'); pg.click('#todayB button:has-text("Change workout")'); pg.wait_for_timeout(300)
    pg.click('#cwSheet button:has-text("Add an exercise")'); pg.wait_for_timeout(300)
    pg.fill('#exSheetQ', 'cable preacher'); pg.wait_for_timeout(200)
    pg.click('#exSheetList .ex-row[data-id="%s"]' % LIB); pg.wait_for_timeout(400)
    pg.evaluate(CLOSE)
    check('it is now on Upper B', LIB in pg.evaluate("paList('upper-b').map(x=>x.id)"))
    open_lift(pg, LIB)
    check('the library lift is open', pg.evaluate("PA.ex") == LIB)
    e = empty(pg)
    check('no history: No weight yet. Start light and add weight each set.', e.startswith('No weight yet. Start light and add weight each set.'), e)
    check('no reference line before any biceps lift is logged', 'Your ' not in e, e)
    check('no number is filled in', pg.input_value('#paW') == '' and not pg.evaluate("PA.wLb>0"), pg.input_value('#paW'))
    # Log a biceps lift, then come back.
    open_lift(pg, 'incline-db-curl')
    pg.fill('#paW', '30'); pg.dispatch_event('#paW', 'change'); pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    open_lift(pg, LIB)
    e = empty(pg)
    check('a biceps lift logged: one reference line, Your Incline Dumbbell Curl: 30 lbs', 'Your Incline Dumbbell Curl: 30 lbs' in e and e.count('Your ') == 1, e)
    check('still nothing filled in', pg.input_value('#paW') == '', pg.input_value('#paW'))
    check('no dash, exclamation mark, NaN or undefined', not bad(e), e)
    pg.fill('#paW', '20'); pg.dispatch_event('#paW', 'change'); pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    check('after reload the set on the library lift is saved', pg.evaluate("(id)=>(sessions[id]||[]).some(e=>e.s1&&e.s1.w===20)", LIB))
    open_lift(pg, LIB)
    check('once logged, the empty state is gone', empty(pg) == '', empty(pg))
    # 8.94 (asked for): a planned lift with no history gets no guessed weight, so it shows the empty state too.
    open_lift(pg, pg.evaluate("paList('upper-b').find(x=>x.maxKey&&x.maxPct).id"))
    check('a planned lift with no history shows the empty state and a blank box', empty(pg) != '' and not pg.evaluate("PA.wLb>0"), empty(pg))
    check('no page errors', not errs, errs[:2])
    b.close()
done()
