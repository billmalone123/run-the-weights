"""8.74 The Today ring agrees with the week strip. As a user on Thursday Nov 19 2026: a partly logged day, a day ended
with Finish for today, a day ended with DONE and a logged rest day. The ring counts exactly the workout checks on the
strip; a partial day never counts; a logged rest day is named in the line beside the ring, not in the count."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
LOG = """([day, d, n]) => { const w = currentTrainWeek; splitDayExercises(day).slice(0, n).forEach(ex => { (sessions[ex.id] = sessions[ex.id] || []).push({ d, week: w, day, weight: 50, reps: 8, s1: { w: 50, r: 8 } }); }); saveSessions(); }"""
FIN = """([d, day, f]) => { finTimes[d + '|' + day] = Object.assign({}, finTimes[d + '|' + day], { f }); finSaveTimes(); invalidateBuild(); }"""
STATE = """() => { renderWeekGlance(); renderTodayB(); const n = tbWeek.querySelector('.tb-ring-n').textContent.split('/');
  const cells = [...document.querySelectorAll('#tbStrip .wg-day')];
  return { ring: +n[0], planned: +n[1], workChecks: cells.filter(c => c.classList.contains('done') && !/Logged/.test(c.innerText)).length,
    restChecks: cells.filter(c => c.classList.contains('done') && /Logged/.test(c.innerText)).length,
    copy: tbWeek.querySelector('.tb-week-copy').textContent }; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844)
    pg.evaluate("localStorage.setItem('monk_done_rule_v1',JSON.stringify({v:1,since:'2026-01-01'}))")
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'today')
    wk = pg.evaluate("splitWeekOf(currentTrainWeek)"); dates = pg.evaluate("weekDatesOf(currentTrainWeek)")
    work = [i for i in range(4) if wk[i] != 'rest']; rest = [i for i in range(4) if wk[i] == 'rest']
    check('the plan has three workouts and a rest day by Thursday', len(work) >= 3 and rest, wk)
    s = pg.evaluate(STATE)
    check('nothing logged: 0 on the ring, no check', s['ring'] == 0 and s['workChecks'] == 0, s)
    a, c, d = work[0], work[1], work[2]
    pg.evaluate(LOG, [wk[a], dates[a], 1])
    s = pg.evaluate(STATE)
    check('a partly logged day: no check and not counted', s['ring'] == 0 and s['workChecks'] == 0, s)
    pg.evaluate(LOG, [wk[c], dates[c], 99]); pg.evaluate(FIN, [dates[c], wk[c], 1])
    s = pg.evaluate(STATE)
    check('Finish for today: one check, ring says 1', s['ring'] == 1 == s['workChecks'], s)
    pg.evaluate(LOG, [wk[d], dates[d], 99]); pg.evaluate(FIN, [dates[d], wk[d], 2])
    s = pg.evaluate(STATE)
    check('DONE: two checks, ring says 2', s['ring'] == 2 == s['workChecks'], s)
    r = rest[0]
    pg.evaluate("(d)=>{localStorage.setItem('monk_cardio_v1',JSON.stringify({v:1,list:[{id:'c1',d,a:'walk',m:30}]}))}", dates[r])
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'today')
    s = pg.evaluate(STATE)
    check('a logged rest day: strip check, ring still counts workouts only', s['restChecks'] == 1 and s['ring'] == 2 == s['workChecks'], s)
    check('the line names the rest day', 'Plus one rest day logged.' in s['copy'] and 'Two done.' in s['copy'], s['copy'])
    check('no dash or exclamation mark in the line', '!' not in s['copy'] and ' - ' not in s['copy'], s['copy'])
    pg.evaluate("(k)=>{finTimes[k].o=1;finSaveTimes();invalidateBuild()}", dates[d] + '|' + wk[d])
    s = pg.evaluate(STATE)
    check('Reopen: check gone and ring drops with it', s['ring'] == 1 == s['workChecks'], s)
    # Days logged before the DONE rule began keep the 70 percent rule: the strip and the ring agree on them too.
    pg.evaluate("localStorage.setItem('monk_done_rule_v1',JSON.stringify({v:1,since:'2099-01-01'}))")
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'today')
    s = pg.evaluate(STATE)
    check('old rule days: the ring counts what the strip checks', s['ring'] == s['workChecks'] and s['ring'] >= 2, s)
    check('no page errors', not errs, errs[:2])
    b.close()
done()
