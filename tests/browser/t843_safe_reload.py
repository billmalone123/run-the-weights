"""8.43: a new version reloads the page only when it is safe. Never while a field has focus, right after typing, with an edited set on the Lift card that is not logged, or with a note waiting to save. Get the app page has the update and icon lines."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
MSG = "navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{type:'RELOAD'}}))"
MARK = "window.__mark=1"
ALIVE = "window.__mark===1"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, w=390, h=844, clock=False)
    go(pg, 'training'); pg.wait_for_timeout(500)
    check('idle page is safe to reload', pg.evaluate("swReloadSafe()") is True)
    # Focused field: the reload waits.
    pg.evaluate("var i=document.createElement('input');i.id='tInp';document.body.appendChild(i);i.focus()")
    check('a focused field blocks the reload', pg.evaluate("swReloadSafe()") is False)
    pg.evaluate(MARK); pg.evaluate(MSG); pg.wait_for_timeout(2500)
    check('RELOAD while a field has focus does not reload', pg.evaluate(ALIVE))
    # Typing just now: still waits after blur, then reloads once quiet.
    pg.keyboard.type('5'); pg.evaluate("tInp.blur()")
    check('typing in the last 3 s blocks the reload', pg.evaluate("swReloadSafe()") is False)
    pg.wait_for_timeout(1000)
    check('one second after typing the page is still there', pg.evaluate(ALIVE))
    pg.wait_for_timeout(5000)
    check('once quiet and unfocused, the waiting reload happens', not pg.evaluate("window.__mark===1"))
    # Lift card draft: edited, not logged.
    pg.wait_for_timeout(1500); go(pg, 'training'); pg.wait_for_timeout(600)
    has = pg.evaluate("!!document.getElementById('paW')")
    if has:
        pg.evaluate("paSet('w','135');document.activeElement&&document.activeElement.blur()")
        pg.wait_for_timeout(3200)
        check('an edited set on the Lift card that is not logged blocks the reload', pg.evaluate("swReloadSafe()") is False)
        pg.evaluate("PA.key=null;renderPlanActive()")
        check('a fresh card with nothing edited is safe again', pg.evaluate("swReloadSafe()") is True)
    else:
        check('Lift card shows on the seeded day', False, 'no #paW')
    # Dirty note.
    pg.evaluate("var n=document.createElement('textarea');n.className='lift-note-input';n.dataset.dirty='1';document.body.appendChild(n)")
    check('a note waiting to save blocks the reload', pg.evaluate("swReloadSafe()") is False)
    pg.evaluate("document.querySelectorAll('.lift-note-input').forEach(n=>n.dataset.dirty='')")
    check('saved notes do not block it', pg.evaluate("swReloadSafe()") is True)
    check('no page errors', not errs, errs); ctx.close()
    # Get the app page.
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); g = ctx.new_page()
    g.goto(ORIGIN + 'get.html'); g.wait_for_timeout(500)
    t = g.evaluate("document.body.innerText")
    check('Get the app has the update line', 'If something looks old, close the app fully and reopen it.' in t)
    check('Get the app has the icon line', 'If the icon looks old, back up in Settings, remove the app and add it again.' in t)
    check('Get the app has no dashes or exclamation marks', not any(c in t for c in '-–—!'))
    check('Something wrong stays hidden with no support email', not g.evaluate("getComputedStyle(help).display!=='none'"))
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
