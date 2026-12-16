"""8.83 isolation audit. With Labs off, accounts (8.82) and Labs counts (8.83) leave a normal user untouched.
For a fresh profile and for one with existing data: no request to /api/account or /api/count (even after the
backup timer, the app going to the background and every count hook called by hand), no new localStorage key, no
sign in, backup or counts text anywhere, and Settings and the four tabs read exactly as before.
'Before' is the baselines/t884_*.json files, written from 8.81 (the last build without accounts) with
RTW_UPDATE_BASELINES=1 RTW_URL=<an 8.81 build>. Run against 8.81 the checks pass trivially, by design."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
UI = ['Sign in', 'Signed in', 'Sign out', 'Save now', 'Last saved', 'Backup is off', 'Use backup', 'Keep this phone',
      'Labs counts', 'Start counting', 'Delete my account']
KEYS = "Object.keys(localStorage).sort()"
def text(pg, sel): return re.sub(r'Version 8\.\d+(\.\d+)?', 'Version X', pg.evaluate("s=>{const e=document.querySelector(s);return e?e.innerText:''}", sel))
def run(b, name, seed):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs, calls = [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('request', lambda r: calls.append(r.url) if '/api/' in r.url else None)
    pg.clock.install(time=T0)
    if seed: pg.add_init_script(INIT)
    pg.goto(URL); pg.wait_for_timeout(1200)
    if seed: pg.evaluate(SEED); pg.reload(); pg.wait_for_timeout(1500)
    tabs = {}
    for t in ['today', 'training', 'running', 'calendar']:
        pg.evaluate("t=>{try{goTab(t)}catch(e){}scrollTo(0,0)}", t); pg.wait_for_timeout(400); tabs[t] = text(pg, 'body')
        # 8.92 (other-session-log, asked for): the rest day card gains one button, Log a session, after Log cardio.
        # The queue item allows exactly this new entry for existing users, so only that one line is taken out
        # before the compare with the 8.81 baseline; anything else new still fails.
        tabs[t] = tabs[t].replace('\nLog cardio\nLog a session\n', '\nLog cardio\n', 1)
        # 8.94 (add-card-weight, asked for): the box holds today's weight with Last under it, the Plan line is gone,
        # and with no history the box is blank (the 8.81 text showed an invented 45 lbs). Map exactly those back.
        if t == 'training' and '\nLast 215\nLBS' in tabs[t]:
            tabs[t] = (tabs[t].replace('\nLast 215\nLBS', '\nLBS', 1).replace('+\nLOG SET 1', '+\n\nPlan 220\n\nLOG SET 1', 1)
                       .replace('Set 2\n220 lbs', 'Set 2\n215 lbs', 1))
        if t == 'training':
            tabs[t] = (tabs[t].replace('No weight yet. Start light and add weight each set.\n\n', '', 1)
                       .replace('Set 2\n5 to 8 reps', 'Set 2\n45 lbs · 5 to 8 reps', 1))
    pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(400)
    settings = text(pg, '#settingsModal')
    acct_shown = pg.evaluate("['acctPanel','countLine','labsPanel'].some(i=>{const e=document.getElementById(i);return !!e&&!e.hidden&&e.getClientRects().length>0})")
    pg.evaluate("closeSettingsModal()"); pg.wait_for_timeout(200)
    keys0 = pg.evaluate(KEYS)
    #  Everything that could send: each count hook by hand, the 30 s backup timer, and the app going to the background.
    pg.evaluate("for (const f of ['labsCount']) if (typeof window[f]==='function') ['open','done','share','swap'].forEach(e=>window[f](e)); if (typeof labsCountOpen==='function') labsCountOpen()")
    pg.clock.run_for(65000)
    pg.evaluate("Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));window.dispatchEvent(new Event('pagehide'))")
    pg.wait_for_timeout(800)
    keys1 = pg.evaluate(KEYS)
    seen = '\n'.join(tabs.values()) + '\n' + settings
    check(name + ': no request to /api/account or /api/count', not any('/api/account' in u or '/api/count' in u for u in calls), calls[:4])
    check(name + ': no Labs key written', not any(k.startswith('monk_labs') for k in keys1), keys1)
    check(name + ': the same storage keys as before accounts', keys1 == baseline('t884_keys_' + name, keys1), keys1)
    check(name + ': nothing written by the timer, background or count hooks', keys1 == keys0, sorted(set(keys1) ^ set(keys0)))
    check(name + ': no sign in, backup or counts text anywhere', not [w for w in UI if w in seen], [w for w in UI if w in seen])
    check(name + ': no accounts, counts or Labs panel in Settings', not acct_shown)
    check(name + ': Settings reads exactly as before', settings == baseline('t884_settings_' + name, settings))
    check(name + ': the four tabs read exactly as before', tabs == baseline('t884_tabs_' + name, tabs), [t for t in tabs])
    check(name + ': no page errors', not errs, errs[:2])
    ctx.close()
with sync_playwright() as p:
    b = p.chromium.launch()
    run(b, 'fresh', False)
    run(b, 'existing', True)
    b.close()
sys.exit(1 if done() else 0)
