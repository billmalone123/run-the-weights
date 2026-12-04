"""8.69 back after a break. The last logged lift was 20 days before Thursday Nov 19 2026. Today asks once: It has
been 20 days. Start about 10 percent lighter this week? Yes lowers this week's suggested weights by about 10
percent (to 2.5), shows on the Lift tab, survives a reload and can be undone from the same card that day. No thanks
keeps normal weights and can be changed that day. The next day the card is gone; the next week weights are normal.
Saved maxes and logged sets never change. Fewer than 14 days, or a new user with nothing logged, never sees it."""
import sys, os, re, json, datetime; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
EX = 'flat-bb-bench'
def seed(days_ago):
    d = (T0 - datetime.timedelta(days=days_ago)).strftime('%Y-%m-%d')
    return ("if(!localStorage.getItem('x_seeded')){localStorage.setItem('x_seeded','1');localStorage.setItem('monk_mode_maxes_v1',JSON.stringify({squat:300,bench:225,ohp:135}));"
            "localStorage.setItem('monk_sessions_v1',JSON.stringify({'%s':[{d:'%s',week:0,day:'upper-a',weight:150,reps:8,s1:{w:150,r:8}}]}))}" % (EX, d))
def open_at(ctx, when, errs):
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=when); pg.goto(URL); pg.wait_for_timeout(1400); pg.evaluate(CLOSE); go(pg, 'today'); return pg
def target(pg): return pg.evaluate("(()=>{const x=EXERCISES.find(e=>e.id==='%s');return effectiveTarget(x,getHistory(x.id)).weight})()" % EX)
def card(pg): return pg.evaluate("(()=>{const e=document.getElementById('todayGap');return e.style.display==='none'?'':e.innerText})()")
def stored(pg): return pg.evaluate("[localStorage.monk_mode_maxes_v1, localStorage.monk_sessions_v1]")
def lift_shows(pg, w):
    go(pg, 'training'); pg.evaluate("switchDay('upper-a')"); pg.wait_for_timeout(300)
    t = pg.evaluate("document.getElementById('planActive').innerText")
    go(pg, 'today'); return ('%g' % w) in t
def bad(t): return re.search(r'NaN|undefined|[‐-―−!]| - ', t)
with sync_playwright() as p:
    b = p.chromium.launch()
    # Yes, then undo, then yes again; next day and next week.
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); errs = []
    ctx.add_init_script(INIT + seed(20) + "if(!localStorage.getItem('x_split')){localStorage.setItem('x_split','1')}")
    pg = open_at(ctx, T0, errs)
    pg.evaluate("setSplit('upper-lower')"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'today')
    s0 = stored(pg); w0 = target(pg)
    c = card(pg)
    check('20 days away: the card asks once, in plain words', 'It has been 20 days. Start about 10 percent lighter this week?' in c and pg.is_visible('#gapYes') and pg.is_visible('#gapNo'), c)
    check('the buttons are 44 px or taller', pg.evaluate("[...document.querySelectorAll('#todayGapBtns button')].every(b=>b.getBoundingClientRect().height>=44)"))
    check('nothing changes before an answer', target(pg) == w0 and stored(pg) == s0)
    pg.click('#gapYes'); pg.wait_for_timeout(300)
    w1 = target(pg); exp = round(w0 * 0.9 / 2.5) * 2.5
    check('Yes: suggested weight about 10 percent lighter, to 2.5 (%g to %g)' % (w0, exp), w0 > 0 and w1 == exp, [w0, w1])
    check('Yes: the Lift tab shows the lighter weight', lift_shows(pg, w1))
    check('Yes: the card says so and offers the way back', 'about 10 percent lighter this week' in card(pg) and pg.is_visible('#gapUndo'), card(pg))
    check('Yes: saved maxes and logged sets are untouched', stored(pg) == s0)
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'today')
    check('after reload the lighter week stays and the card still offers the way back', target(pg) == w1 and pg.is_visible('#gapUndo'), card(pg))
    pg.click('#gapUndo'); pg.wait_for_timeout(300)
    check('Use normal weights puts them back the same day', target(pg) == w0 and 'Normal weights this week.' in card(pg), card(pg))
    pg.click('#gapUndo'); pg.wait_for_timeout(300)
    check('and it can be turned back on the same day', target(pg) == w1)
    check('no dash, exclamation mark, NaN or undefined on the card', not bad(card(pg)), card(pg))
    pg.close()
    pg = open_at(ctx, T0 + datetime.timedelta(days=1), errs)
    check('next day: the card is gone, nothing asked again', card(pg) == '', card(pg))
    check('next day, same week: still lighter', target(pg) == w1)
    pg.close()
    pg = open_at(ctx, T0 + datetime.timedelta(days=7), errs)
    check('next week: weights are normal again, no card', target(pg) != w1 and card(pg) == '', [target(pg), card(pg)])
    check('next week: saved maxes and logged sets are untouched', stored(pg) == s0)
    check('no page errors (yes)', not errs, errs[:2]); ctx.close()
    # No thanks.
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); errs = []
    ctx.add_init_script(INIT + seed(20))
    pg = open_at(ctx, T0, errs); w0 = target(pg)
    pg.click('#gapNo'); pg.wait_for_timeout(300)
    check('No thanks: weights stay normal and the card offers to go lighter that day', target(pg) == w0 and 'Normal weights this week.' in card(pg) and pg.is_visible('#gapUndo'), card(pg))
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'today')
    check('No thanks after reload: still normal, not asked again', target(pg) == w0 and 'It has been' not in card(pg), card(pg))
    pg.close()
    pg = open_at(ctx, T0 + datetime.timedelta(days=1), errs)
    check('No thanks, next day: the card is gone', card(pg) == '')
    check('no page errors (no thanks)', not errs, errs[:2]); ctx.close()
    # Short gaps and new users never see it.
    for days, label in [(13, '13 days'), (None, 'a new user with nothing logged')]:
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); errs = []
        ctx.add_init_script(INIT + (seed(days) if days else ''))
        pg = open_at(ctx, T0, errs)
        check('%s: no card' % label, card(pg) == '')
        ctx.close()
    b.close()
done()
