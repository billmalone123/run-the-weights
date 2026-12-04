"""8.68 one rule for done: only DONE counts a day as done. As a user on Thursday Nov 19 2026 (upper lower, Upper B):
log a set on 80 percent of the planned lifts and stop. Today has no Done today line, the strip has no check, the week
count, the roundup and the week done check all say not done, after a reload too. Press DONE: done everywhere.
Reopen: not done everywhere, with its marker. DONE again: done again."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
def tap_lift(pg, i):
    #  Taps the lift's own row on the workout screen.
    ok = pg.evaluate("""(i)=>{const id=paList('upper-b')[i].id;if(PA.ex===id)return true;const b=[...document.querySelectorAll('#planActive .pa-lift-done')].find(x=>(x.getAttribute('onclick')||'').includes("'"+id+"'"));if(b)b.click();return !!b}""", i)
    pg.wait_for_timeout(200); return ok
def state(pg):
    go(pg, 'today')
    t = pg.inner_text('#todayB')
    return {
        'doneToday': 'Done today: Upper' in t,
        'check': pg.evaluate("!!document.querySelectorAll('.ws .wg-day')[3].querySelector('svg')"),
        'dayDone': pg.evaluate("(()=>{const r=weekRangeKeys(currentTrainWeek);return dayDoneOn('upper-b',currentTrainWeek,r[0],r[1])})()"),
        'count': pg.evaluate("(()=>{const r=weekRangeKeys(currentTrainWeek);return splitDayIds().filter(id=>dayDoneOn(id,currentTrainWeek,r[0],r[1])).length})()"),
        'weekDone': pg.evaluate("finWeekDone(currentTrainWeek)"),
    }
def reload(pg): pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, seed=False)
    pg.evaluate("setSplit('upper-lower')"); reload(pg)
    check('Thursday is Upper B', pg.evaluate("activeSplit().week[3]") == 'upper-b')
    pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(500)
    n = len(pg.evaluate("paList('upper-b')")); k = -(-n * 8 // 10)
    for i in range(k):
        tap_lift(pg, i)
        if not pg.evaluate("PA.wLb>0"): pg.fill('#paW', '50'); pg.dispatch_event('#paW', 'change')
        pg.click('#paLogBtn'); pg.wait_for_timeout(250)
    logged = pg.evaluate("(()=>{const r=weekRangeKeys(currentTrainWeek);return dayLiftsOn('upper-b',currentTrainWeek,r[0],r[1])})()")
    check('80 percent of the planned lifts have a set (%d of %d), no DONE' % (k, n), logged['done'] == k and logged['total'] == n and k / n >= 0.8, logged)
    for when in ['now', 'after reload']:
        if when != 'now': reload(pg)
        s = state(pg)
        check('80 percent, no DONE, %s: not done anywhere' % when, s == {'doneToday': False, 'check': False, 'dayDone': False, 'count': 0, 'weekDone': False}, s)
    go(pg, 'training'); pg.evaluate("switchDay('upper-b')"); pg.wait_for_timeout(300)
    pg.click('#paDoneBtn'); pg.wait_for_timeout(500)
    r = pg.inner_text('#finSheet')
    check('the roundup after DONE counts the day', '1 of 4 workouts this week' in r, r)
    pg.evaluate("finClose(true)")
    for when in ['now', 'after reload']:
        if when != 'now': reload(pg)
        s = state(pg)
        check('DONE pressed, %s: done everywhere' % when, s['doneToday'] and s['check'] and s['dayDone'] and s['count'] == 1, s)
    pg.click('#todayB .tb-doneday .tb-reopen'); pg.wait_for_timeout(500)
    check('Reopen goes back to the workout', pg.evaluate("document.body.dataset.tab") == 'training')
    check('Reopen keeps its marker', pg.evaluate("Object.values(finTimes).some(f=>f.o===1)"))
    for when in ['now', 'after reload']:
        if when != 'now': reload(pg)
        s = state(pg)
        check('reopened, %s: not done anywhere' % when, not s['doneToday'] and not s['check'] and not s['dayDone'] and s['count'] == 0, s)
    go(pg, 'training'); pg.evaluate("switchDay('upper-b')"); pg.wait_for_timeout(300)
    pg.click('#paDoneBtn'); pg.wait_for_timeout(500); pg.evaluate("finClose(true)")
    s = state(pg)
    check('DONE again: done everywhere again', s['doneToday'] and s['check'] and s['dayDone'] and s['count'] == 1, s)
    check('no page errors', not errs, errs[:3]); ctx.close()
    # Old data: a day logged before this build first ran keeps the 70 percent rule, so history reads as before.
    ctx, pg, errs = page(b, 390, 844, seed=False, init=INIT + "localStorage.setItem('monk_done_rule_v1',JSON.stringify({v:1,since:'2026-11-18'}));")
    pg.evaluate("setSplit('upper-lower')"); reload(pg)
    pg.evaluate("""(()=>{const l=buildSession('upper-a',currentTrainWeek).list;l.slice(0,Math.ceil(l.length*0.8)).forEach(ex=>{(sessions[ex.id]=sessions[ex.id]||[]).push({d:'2026-11-16',week:currentTrainWeek,day:'upper-a',weight:50,reps:8,s1:{w:50,r:8},variant:activeVariant(ex)})});saveSessions()})()""")
    reload(pg)
    check('a day logged before the rule began, 80 percent, no DONE: still done as before', pg.evaluate("(()=>{const r=weekRangeKeys(currentTrainWeek);return dayDoneOn('upper-a',currentTrainWeek,r[0],r[1])})()"))
    check('its strip day keeps reading as logged, the start date is kept', pg.evaluate("JSON.parse(localStorage.monk_done_rule_v1).since") == '2026-11-18')
    ctx.close()
    b.close()
done()
