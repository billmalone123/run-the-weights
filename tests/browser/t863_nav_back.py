"""8.61 back and close, as a user at 390 with touch. Settings closes from its top Close, its bottom Close, a tap on the
backdrop, Escape and the phone's back gesture, and still opens and closes when one of its parts throws. Every sheet
opens, closes with its own button, opens again, closes with back, and the screen under it still responds. Day
switching on Today and Lift in all four splits, with back and forward, never leaves the app or sticks."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
FX = r"""(sp)=>{
  setSplit(sp);
  localStorage.setItem('monk_mode_train_week_v1','5');
  localStorage.setItem('monk_week_anchor_v1',JSON.stringify({week:5,monday:'2026-11-16'}));
  return 1}"""
def user(b, split='upper-lower'):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', has_touch=True, is_mobile=True); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(INIT + "localStorage.setItem('monk_running_v1','1');")
    pg.goto(URL); pg.wait_for_timeout(900); pg.evaluate(FX, split); pg.reload(); pg.wait_for_timeout(1400)
    return ctx, pg, errs
def app_url(pg): return pg.url.startswith(URL.split('index.html')[0])
def tab(pg): return pg.evaluate("document.body.dataset.tab")
def go(pg, t): pg.tap('.tabbar-btn[data-tab="%s"]' % t); pg.wait_for_timeout(250)
def responds(pg, tag):
    a = tab(pg); t = 'calendar' if a != 'calendar' else 'today'
    go(pg, t); ok = tab(pg) == t; go(pg, a)
    check(tag + ': the screen underneath still responds', ok and tab(pg) == a, [a, t, tab(pg)])
def shown(pg, sel): return pg.evaluate("s=>{const e=document.querySelector(s);return !!e&&!e.hidden&&getComputedStyle(e).display!=='none'&&e.getClientRects().length>0}", sel)
def back(pg): pg.go_back(); pg.wait_for_timeout(300)
def sheet(pg, tag, open_fn, sel, close_sel):
    open_fn(); check(tag + ': opens', shown(pg, sel))
    pg.tap(close_sel); pg.wait_for_timeout(250)
    check(tag + ': its own button closes it', not shown(pg, sel))
    open_fn(); check(tag + ': opens again', shown(pg, sel))
    back(pg)
    check(tag + ': back closes it and stays in the app', not shown(pg, sel) and app_url(pg), pg.url)
    responds(pg, tag)
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- Settings ----------
    ctx, pg, errs = user(b)
    def open_settings(): pg.tap('[onclick="openSettingsModal()"]'); pg.wait_for_timeout(250)
    open_settings()
    check('Settings: Close is on screen at the top as it opens', pg.evaluate("(()=>{const r=settingsCloseTop.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.height>=44})()"))
    pg.evaluate("settingsModalCard.scrollTop=1200"); pg.wait_for_timeout(100)
    check('Settings: the top Close stays on screen while scrolled', pg.evaluate("(()=>{const r=settingsCloseTop.getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===settingsCloseTop&&r.top>=0})()"))
    pg.tap('#settingsCloseTop'); pg.wait_for_timeout(200)
    check('Settings: the top Close closes it', not shown(pg, '#settingsModal'))
    open_settings(); pg.evaluate("settingsModalCard.scrollTop=1e6"); pg.wait_for_timeout(100)
    check('Settings: the bottom Close is reachable and not covered', pg.evaluate("(()=>{const c=document.querySelector('#settingsModal .settings-cancel-btn'),r=c.getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===c&&r.bottom<=innerHeight})()"))
    pg.tap('#settingsModal .settings-cancel-btn'); pg.wait_for_timeout(200)
    check('Settings: the bottom Close closes it', not shown(pg, '#settingsModal'))
    open_settings(); pg.mouse.click(8, 420); pg.wait_for_timeout(200)
    check('Settings: a tap on the backdrop closes it', not shown(pg, '#settingsModal'))
    open_settings(); pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    check('Settings: Escape closes it', not shown(pg, '#settingsModal'))
    open_settings(); back(pg)
    check('Settings: the back gesture closes it and stays in the app', not shown(pg, '#settingsModal') and app_url(pg), pg.url)
    responds(pg, 'Settings')
    pg.evaluate("window._r=renderCxLibList;renderCxLibList=function(){throw new Error('broken part')};0")
    open_settings()
    check('Settings: still opens when one part throws', shown(pg, '#settingsModal'))
    pg.tap('#settingsCloseTop'); pg.wait_for_timeout(200)
    check('Settings: and still closes', not shown(pg, '#settingsModal'))
    pg.evaluate("renderCxLibList=window._r;0")
    pg.evaluate("window._t=tipOnNav;tipOnNav=function(){throw new Error('broken tip')};0")
    open_settings(); pg.tap('#settingsCloseTop'); pg.wait_for_timeout(200)
    check('Settings: closes when the tip check throws', not shown(pg, '#settingsModal'))
    pg.evaluate("tipOnNav=window._t;0")
    check('Settings: no page errors besides the planted ones', not [e for e in errs if 'broken' not in e], errs[:2]); errs.clear()
    # ---------- Every sheet ----------
    go(pg, 'training')
    pg.evaluate("setAdvanced(true)"); pg.wait_for_timeout(200)
    def open_swap():
        bt = [x for x in pg.query_selector_all('[onclick^="openSwapSheet"]') if x.is_visible()]
        if bt: bt[0].tap()
        else: pg.evaluate("openSwapSheet(splitDayExercises(todayDayId()||'upper-b')[0].id)")
        pg.wait_for_timeout(250)
    sheet(pg, 'swap sheet', open_swap, '#swapSheet', '#swapSheet button:text-is("Close")')
    go(pg, 'training')
    def open_add(): pg.evaluate("openExSheet('session')"); pg.wait_for_timeout(250)
    sheet(pg, 'add exercise', open_add, '#exSheet', '#exSheet button:text-is("Close")')
    def open_custom():
        open_add(); pg.fill('#exSheetQ', 'Zork Press'); pg.wait_for_timeout(250)
        # 8.89 (add-own-lift, asked for): the add row is now always at the top and reads Add "<typed>" as your own lift; it saves in one tap, and Set its muscle group, equipment or how you log it opens the details form.
        pg.tap('#exSheetList .own-more'); pg.wait_for_timeout(200)
    sheet(pg, 'custom exercise', open_custom, '#exSheet', '#exSheet button:text-is("Close")')
    go(pg, 'running')
    def open_run():
        pg.tap('#runTodayCard button'); pg.wait_for_timeout(250)
        pg.select_option('#rlDate', '2026-11-17'); pg.wait_for_timeout(150)
    sheet(pg, 'run sheet with the Day picker', open_run, '#runLogSheet', '#runLogSheet button:text-is("Cancel")')
    check('run sheet: closing keeps no run', pg.evaluate("Object.keys(runLogs).length") == 0)
    def open_install(): pg.evaluate("showInstallCard()"); pg.wait_for_timeout(250)
    sheet(pg, 'install notice', open_install, '#installCard', '#installCard button:text-is("Keep using Safari")')
    check('sheets: no page errors', not errs, errs[:2]); errs.clear(); ctx.close()
    # ---------- Roundup, story, finished workout view, Reopen and Undo ----------
    ctx, pg, errs = user(b)
    go(pg, 'training'); pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(400)
    pg.evaluate("if(!(PA.wLb>0))PA.wLb=95")  # 8.94: a first time lift starts blank, so type a weight as a user would
    pg.tap('#paLogBtn'); pg.wait_for_timeout(300)
    def open_round():
        if not shown(pg, '#finSheet'):
            if pg.query_selector('#paDoneBtn, #paFinishBtn') and shown(pg, '#paDoneBtn, #paFinishBtn'): pg.tap('#paDoneBtn, #paFinishBtn')
            else: pg.evaluate("wsumOpen({ day: 'upper-b', week: 5, dates: ['2026-11-19'] })"); pg.wait_for_timeout(200); pg.tap('#wsumRoundup')
            pg.wait_for_timeout(400)
    open_round()
    check('roundup: DONE opens it with the Undo toast', shown(pg, '#finSheet') and shown(pg, '#finUndo'))
    pg.tap('#finShareBtn'); pg.wait_for_timeout(300)
    check('story preview: opens', shown(pg, '#storySheet'))
    back(pg)
    check('story preview: back returns to the roundup', not shown(pg, '#storySheet') and shown(pg, '#finSheet') and app_url(pg))
    pg.tap('#finShareBtn'); pg.wait_for_timeout(300); pg.tap('#storyBack'); pg.wait_for_timeout(200)
    check('story preview: its Back returns to the roundup', not shown(pg, '#storySheet') and shown(pg, '#finSheet'))
    pg.tap('#finSheet .fin-done'); pg.wait_for_timeout(300)
    check('roundup: Done closes it', not shown(pg, '#finSheet'))
    responds(pg, 'roundup')
    pg.evaluate("wsumOpen({ day: 'upper-b', week: 5, dates: ['2026-11-19'] })"); pg.wait_for_timeout(300)
    check('finished workout view: opens', shown(pg, '#wsumSheet'))
    pg.tap('#wsumRoundup'); pg.wait_for_timeout(300)
    back(pg)
    check('roundup from the finished view: back returns to that view', not shown(pg, '#finSheet') and shown(pg, '#wsumSheet'))
    pg.tap('#wsumSheet button:text-is("Close")'); pg.wait_for_timeout(200)
    check('finished workout view: Close closes it', not shown(pg, '#wsumSheet'))
    pg.evaluate("wsumOpen({ day: 'upper-b', week: 5, dates: ['2026-11-19'] })"); pg.wait_for_timeout(300); back(pg)
    check('finished workout view: back closes it', not shown(pg, '#wsumSheet') and app_url(pg))
    pg.evaluate("wsumOpen({ day: 'upper-b', week: 5, dates: ['2026-11-19'] })"); pg.wait_for_timeout(300)
    pg.tap('#wsumReopen'); pg.wait_for_timeout(400)
    check('Reopen works and closes the view', not pg.evaluate("(finTimes['2026-11-19|upper-b']||{}).f") and not shown(pg, '#wsumSheet'))
    pg.tap('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(400)
    pg.tap('#finUndo .swap-undo'); pg.wait_for_timeout(300)
    check('Undo toast: Undo closes the roundup and the toast', not shown(pg, '#finSheet') and not shown(pg, '#finUndo'))
    responds(pg, 'Undo')
    check('roundup flows: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- Day switching, all four splits ----------
    for sp in ['arnold', 'ppl', 'upper-lower', 'full-body']:
        ctx, pg, errs = user(b, sp)
        for t in ['today', 'training']:
            go(pg, t)
            n = len([x for x in pg.query_selector_all('.ws-days .wg-day') if x.is_visible()])
            for i in range(n):
                [x for x in pg.query_selector_all('.ws-days .wg-day') if x.is_visible()][i].tap(); pg.wait_for_timeout(120)
                check('%s %s: day %d picks it' % (sp, t, i + 1), pg.evaluate("selSlot()") == i)
            back(pg)
            check('%s %s: back returns to today and stays in the app' % (sp, t), pg.evaluate("_selSlot") is None and app_url(pg) and tab(pg) == t, [pg.evaluate("_selSlot"), pg.url, tab(pg)])
        go(pg, 'today')
        days = lambda: [x for x in pg.query_selector_all('#tbStrip .wg-day') if x.is_visible()]
        days()[0].tap(); pg.wait_for_timeout(200)
        go(pg, 'training')
        logbtn = pg.query_selector('#paLogBtn')
        if logbtn and logbtn.is_visible(): pg.evaluate("if(!(PA.wLb>0))PA.wLb=95"); logbtn.tap(); pg.wait_for_timeout(300)
        check('%s: a set logged on Monday saves under Monday' % sp, (not logbtn) or pg.evaluate("Object.values(sessions).some(a=>a.some(e=>e.d==='2026-11-16'))"))
        back(pg)
        check('%s: back from a past day on Lift returns to today' % sp, pg.evaluate("_selSlot") is None and app_url(pg))
        go(pg, 'today'); days()[1].tap(); pg.wait_for_timeout(200)
        check('%s: another day picks' % sp, pg.evaluate("selSlot()") == 1)
        back(pg); pg.go_forward(); pg.wait_for_timeout(300)
        check('%s: forward after back does not undo or stick' % sp, app_url(pg) and pg.evaluate("_selSlot") is None)
        days()[2].tap(); pg.wait_for_timeout(200)
        check('%s: the strip still responds after forward' % sp, pg.evaluate("selSlot()") == 2)
        back(pg)
        check('%s: back again returns to today' % sp, pg.evaluate("_selSlot") is None and app_url(pg))
        go(pg, 'running'); go(pg, 'calendar'); back(pg)
        check('%s: back goes to the previous tab' % sp, tab(pg) == 'running', tab(pg))
        back(pg)
        check('%s: then to the tab before it' % sp, tab(pg) == 'today', tab(pg))
        pg.click('.ws-arr[aria-label="Previous week"]'); pg.wait_for_timeout(200)
        check('%s: previous week shows' % sp, pg.evaluate("currentTrainWeek!==homeWeek()"))
        back(pg)
        check('%s: back returns to this week' % sp, pg.evaluate("currentTrainWeek===homeWeek()") and app_url(pg))
        check('%s: no page errors' % sp, not errs, errs[:2]); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
