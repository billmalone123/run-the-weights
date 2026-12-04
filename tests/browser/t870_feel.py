"""8.70 how it felt and effort. As a user on Thursday Nov 19 2026 (upper lower, Upper B): log a set and press DONE.
The roundup asks how it felt (five choices) and effort out of 10, both optional. Enter Good and 7: the roundup and all
three story styles show it, reload keeps it, the finished view shows it and Change opens it again to edit; tapping the
chosen feel again clears it. Skip: nothing stored, the finished view says not entered and offers Add. No weight changes."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
REC = r"""window._ft=[];const _f=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t,x,y){if(this.canvas.id==='storyCanvas')window._ft.push(String(t));return _f.apply(this,arguments)};"""
FEEL = "JSON.parse(localStorage.getItem('monk_feel_v1')||'{\"m\":{}}').m"
TARGETS = "JSON.stringify(EXERCISES.filter(x=>x.maxKey).map(x=>{try{return effectiveTarget(x,getHistory(x.id)).weight}catch(e){return null}}))"
def bad(t): return re.search(r'NaN|undefined|[‐-―−!]| - ', t)
def user(b):
    ctx, pg, errs = page(b, 390, 844, seed=False); pg.add_init_script(REC)
    pg.evaluate("setSplit('upper-lower')"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    return ctx, pg, errs
def done_one_set(pg):
    pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(500)
    if not pg.evaluate("PA.wLb>0"): pg.fill('#paW', '50'); pg.dispatch_event('#paW', 'change')
    pg.click('#paLogBtn'); pg.wait_for_timeout(250); pg.click('#paDoneBtn'); pg.wait_for_timeout(500)
def view_from_today(pg):
    go(pg, 'today'); pg.click('#todayB .tb-doneday button:has-text("View")'); pg.wait_for_timeout(400)
    return pg.inner_text('#wsumSheet')
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = user(b)
    done_one_set(pg)
    t0 = pg.evaluate(TARGETS)
    r = pg.inner_text('#finSheet')
    check('after DONE the roundup asks how it felt, both optional', 'How did it feel? Both are optional.' in r and len(pg.query_selector_all('.rd-feel-btns button')) == 5 and pg.is_visible('#rdEff'), r[:300])
    check('the five choices are plain words', pg.evaluate("[...document.querySelectorAll('.rd-feel-btns button')].map(b=>b.textContent)") == ['Great', 'Good', 'Okay', 'Tough', 'Rough'])
    check('every choice is 44 px or larger', pg.evaluate("[...document.querySelectorAll('.rd-feel-btns button, #rdEff')].every(b=>{const r=b.getBoundingClientRect();return r.height>=44})"))
    pg.click('#rdFeel-good'); pg.wait_for_timeout(200); pg.select_option('#rdEff', '7'); pg.wait_for_timeout(200)
    k = list(pg.evaluate(FEEL).keys())
    check('stored under the date and day in monk_feel_v1', pg.evaluate(FEEL) == {'2026-11-19|upper-b': {'f': 'good', 'e': 7}}, pg.evaluate(FEEL))
    r = pg.inner_text('#finSheet')
    check('the roundup shows it', 'Felt good, effort 7 of 10' in r, r)
    check('Good stays chosen and focus stays on the control', pg.get_attribute('#rdFeel-good', 'aria-checked') == 'true' and pg.evaluate("document.activeElement.id") == 'rdEff')
    check('no weight changes from it', pg.evaluate(TARGETS) == t0)
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    for st in ['bold', 'clean', 'lifts']:
        pg.evaluate("window._ft=[]")
        pg.click('#storySheet .story-styles button[data-s="%s"]' % st) if pg.evaluate("RD.style") != st else pg.evaluate("storyPaint()")
        pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
        ft = [x.upper() for x in pg.evaluate("window._ft")]
        check('story %s shows how it felt and the effort' % st, any('FELT GOOD, EFFORT 7 OF 10' in x for x in ft), ft)
        check('story %s: no dash, exclamation mark, NaN or undefined' % st, not any(bad(x) for x in ft if x != 'RUNTHEWEIGHTS.VERCEL.APP'), ft)
    pg.evaluate("storyClose&&storyClose()"); pg.evaluate("finClose(true)")
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    w = view_from_today(pg)
    check('after reload the finished view shows it', 'How it felt: Good, effort 7 of 10' in w, w)
    pg.click('#wsumFeel'); pg.wait_for_timeout(400)
    check('Change opens the roundup with Good chosen and 7 picked', pg.get_attribute('#rdFeel-good', 'aria-checked') == 'true' and pg.input_value('#rdEff') == '7')
    pg.click('#rdFeel-tough'); pg.wait_for_timeout(200)
    check('editing later saves', pg.evaluate(FEEL)['2026-11-19|upper-b'] == {'f': 'tough', 'e': 7})
    pg.click('#rdFeel-tough'); pg.wait_for_timeout(200); pg.select_option('#rdEff', ''); pg.wait_for_timeout(200)
    check('tapping the chosen feel again and None clear it', pg.evaluate(FEEL) == {})
    check('Back returns to the finished view', (pg.click('.fin-done') or True) and pg.wait_for_timeout(300) is None and pg.is_visible('#wsumSheet') and 'How it felt: not entered' in pg.inner_text('#wsumSheet'))
    check('no page errors (enter)', not errs, errs[:2]); ctx.close()
    # Skip.
    ctx, pg, errs = user(b)
    done_one_set(pg)
    pg.click('.fin-done'); pg.wait_for_timeout(300)
    check('skipping stores nothing', pg.evaluate(FEEL) == {})
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    w = view_from_today(pg)
    check('skipped: the finished view says not entered and offers Add', 'How it felt: not entered' in w and pg.inner_text('#wsumFeel') == 'Add', w)
    pg.click('#wsumFeel'); pg.wait_for_timeout(400); pg.click('#rdFeel-great'); pg.wait_for_timeout(200)
    check('Add from the finished view saves', pg.evaluate(FEEL) == {'2026-11-19|upper-b': {'f': 'great'}})
    pg.evaluate("window._dl=null;const u=URL.createObjectURL;URL.createObjectURL=b=>{b.text().then(t=>window._dl=t);return u.call(URL,b)};exportData();0"); pg.wait_for_timeout(500)
    bk = json.loads(pg.evaluate("window._dl") or '{}')
    check('a backup carries it', bk.get('feel', {}).get('m') == {'2026-11-19|upper-b': {'f': 'great'}}, bk.get('feel'))
    check('no page errors (skip)', not errs, errs[:2]); ctx.close()
    b.close()
done()
