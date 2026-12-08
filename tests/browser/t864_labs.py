"""8.63 Labs, as a user at 390. A fresh profile has no Labs section, no badge and no flag on. Six taps on the version
line do nothing; seven ask for the passcode. A wrong passcode says That did not work and stores nothing. The right one
(checked by a stand in for api/labs.js with a made up test passcode) shows Labs; a flag turns on, shows the Labs badge
and survives a reload; Lock Labs clears it all. Public screens are the same with Labs off, locked, or never used."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
TEST_PASS = 'test-only-pass'
BASE = INIT.split("localStorage.setItem('monk_labs_v1'")[0]
def api(route):
    ok = route.request.method == 'POST' and route.request.headers.get('x-labs-secret') == TEST_PASS
    route.fulfill(status=200 if ok else 404, content_type='application/json', body='{"ok":true}' if ok else '{"error":"Not found"}')
def user(b, extra=''):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', has_touch=True); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/api/labs', api)
    pg.clock.install(time=T0); pg.add_init_script(BASE + "localStorage.setItem('monk_running_v1','1');" + extra); pg.goto(URL); pg.wait_for_timeout(1400)
    return ctx, pg, errs
def store(pg): return pg.evaluate("localStorage.getItem('monk_labs_v1')")
def flags(pg): return pg.evaluate("LABS_FLAGS.filter(x=>labsOn(x.name)).map(x=>x.name)")
def open_settings(pg): pg.tap('#navGear'); pg.wait_for_timeout(250)
def taps(pg, n):
    pg.evaluate("settingsVersion.scrollIntoView()")
    for i in range(n): pg.click('#settingsVersion'); pg.wait_for_timeout(40)
    pg.wait_for_timeout(150)
def shown(pg, sel): return pg.evaluate("s=>{const e=document.querySelector(s);return !!e&&!e.hidden&&e.getClientRects().length>0}", sel)
def screens(pg):
    out = {}
    for t in ['today', 'training', 'running', 'calendar']:
        pg.evaluate("t=>goTab(t)", t); pg.wait_for_timeout(250)
        out[t] = pg.evaluate("t=>document.getElementById('tab-'+t).innerText+'|'+document.querySelector('nav').innerText", t)
    open_settings(pg); out['settings'] = pg.evaluate("settingsModalCard.innerText"); pg.tap('#settingsCloseTop'); pg.wait_for_timeout(150)
    return out
def bad(t): return re.search(r'[‐-―!]| - ', t)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = user(b)
    plain = screens(pg)
    check('fresh: no flag is on and nothing is stored', flags(pg) == [] and store(pg) is None)
    check('fresh: no Labs badge in the header', not shown(pg, '#labsBadge'))
    open_settings(pg)
    check('fresh: Settings has no Labs section', not shown(pg, '#labsPanel') and 'Labs' not in pg.evaluate("settingsModalCard.innerText"))
    taps(pg, 6)
    check('six taps on the version line do nothing', not shown(pg, '#labsPanel'))
    pg.wait_for_timeout(1700); taps(pg, 7)
    check('seven taps ask for the passcode', shown(pg, '#labsPanel') and shown(pg, '#labsPass') and pg.evaluate("document.activeElement.id") == 'labsPass')
    check('the passcode panel has no dash or exclamation mark', not bad(pg.inner_text('#labsPanel')), pg.inner_text('#labsPanel'))
    pg.fill('#labsPass', 'wrong guess'); pg.tap('#labsGo'); pg.wait_for_timeout(300)
    check('a wrong passcode says That did not work', pg.inner_text('#labsMsg') == 'That did not work')
    check('a wrong passcode changes nothing', store(pg) is None and flags(pg) == [] and not shown(pg, '#labsBadge'))
    pg.tap('#labsCancel'); pg.wait_for_timeout(150)
    check('Cancel closes the passcode panel', not shown(pg, '#labsPanel'))
    pg.wait_for_timeout(1700); taps(pg, 7)
    pg.fill('#labsPass', TEST_PASS); pg.press('#labsPass', 'Enter'); pg.wait_for_timeout(300)
    check('the right passcode shows Labs with one switch per experiment', shown(pg, '#labsPanel') and len(pg.query_selector_all('#labsPanel .labs-row button')) == pg.evaluate('LABS_FLAGS.length') == 3 and 'Garmin' in pg.inner_text('#labsPanel'))
    check('the passcode itself is never stored', TEST_PASS not in (store(pg) or '') and TEST_PASS not in pg.evaluate("JSON.stringify(localStorage)"))
    check('unlocked with every flag off: no badge, no flag on', flags(pg) == [] and not shown(pg, '#labsBadge'))
    check('the Labs section has no dash or exclamation mark', not bad(pg.inner_text('#labsPanel')), pg.inner_text('#labsPanel'))
    check('Labs buttons are 44 px or more', pg.evaluate("[...document.querySelectorAll('#labsPanel button')].every(b=>b.getBoundingClientRect().height>=44)"))
    pg.tap('#labsPanel button[data-n="garmin_personal"]'); pg.wait_for_timeout(200)
    check('a flag turns on', flags(pg) == ['garmin_personal'] and pg.get_attribute('#labsPanel button[data-n="garmin_personal"]', 'aria-pressed') == 'true')
    check('the Labs badge shows while a flag is on', shown(pg, '#labsBadge') and pg.inner_text('#labsBadge').upper() == 'LABS')
    pg.tap('#labsHide'); pg.wait_for_timeout(150)
    check('Close hides the Labs section', not shown(pg, '#labsPanel'))
    pg.tap('#settingsCloseTop'); pg.wait_for_timeout(150)
    pg.reload(); pg.wait_for_timeout(1400)
    check('after reload the flag is still on with the badge', flags(pg) == ['garmin_personal'] and shown(pg, '#labsBadge'))
    open_settings(pg)
    check('after reload Settings shows Labs without the passcode', shown(pg, '#labsPanel') and not shown(pg, '#labsPass'))
    pg.tap('#labsLock'); pg.wait_for_timeout(200)
    check('Lock Labs clears the unlock and every flag', flags(pg) == [] and json.loads(store(pg)) == {'v': 1, 'unlocked': False, 'flags': {}})
    check('Lock Labs hides the section and the badge', not shown(pg, '#labsPanel') and not shown(pg, '#labsBadge'))
    pg.tap('#settingsCloseTop'); pg.wait_for_timeout(150)
    check('locked: public screens are the same as never used', screens(pg) == plain)
    check('no page errors', not errs, errs[:2]); ctx.close()
    # Flags stored but Labs locked, or a flag name not in the registry: nothing is on.
    ctx, pg, errs = user(b, "localStorage.setItem('monk_labs_v1',JSON.stringify({v:1,unlocked:false,flags:{garmin_personal:true,analytics_debug:true}}));")
    check('flags left on while locked are off', flags(pg) == [] and not shown(pg, '#labsBadge'))
    check('locked with flags stored: public screens are the same', screens(pg) == plain)
    ctx.close()
    ctx, pg, errs = user(b, "localStorage.setItem('monk_labs_v1',JSON.stringify({v:1,unlocked:true,flags:{made_up:true,garmin_personal:'yes'}}));")
    check('an unknown flag or a value other than true is never on', flags(pg) == [] and not pg.evaluate("labsOn('made_up')") and not shown(pg, '#labsBadge'))
    ctx.close()
    ctx, pg, errs = user(b, "localStorage.setItem('monk_labs_v1',JSON.stringify({v:1,unlocked:true,flags:{garmin_personal:true,analytics_debug:true}}));")
    on = screens(pg)
    nob = lambda t: re.sub(r'(?:(?<=\|)|\n)LABS(?=\n|$)', '', t, flags=re.I)
    check('all flags on: the only change on the four tabs is the Labs badge', all(nob(on[t]) == plain[t] for t in ['today', 'training', 'running', 'calendar']) and all('LABS' in on[t].upper() for t in ['today', 'training']), [t for t in on if t != 'settings' and nob(on[t]) != plain[t]])
    open_settings(pg)
    lp = pg.evaluate("labsPanel.innerText"); full = pg.evaluate("settingsModalCard.innerText")
    pg.evaluate("labsPanel.hidden=true;0"); rest = pg.evaluate("settingsModalCard.innerText")
    check('all flags on: Settings differs only by the Labs section', 'Lock Labs' in lp and rest == plain['settings'] and full != rest)
    check('no page errors with every flag on', not errs, errs[:2]); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
