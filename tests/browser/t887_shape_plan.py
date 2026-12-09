"""8.86 run plan with no race, "Just getting in shape". For each of the four answers to What can you run right now
without stopping? on a fresh profile: the goal is picked in the race setup, week 1 starts at the mapped step, the
setup states how many runs you get, the Run tab and Today show the plan in minutes with no pace, it survives a
reload, and a backup carries the start date. A Hard week repeats its step. An existing race profile stays byte for
byte identical and anyone who never picks the goal sees no change. An older backup without the start date restores."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
NOW = {'Not yet': (0, 1), 'About 5 minutes': (5, 4), 'About 10 minutes': (10, 5), '20 minutes or more': (20, 7)}
DUMP = "JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]))"
NAV = ('monk_mode_last_tab_v1', 'monk_mode_last_day_v1')
def stored(pg): return [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in NAV]
def bad(t): return re.search(r'[‐-―!]| - |NaN|undefined', t)
def pick_shape(pg):
    pg.evaluate("openRaceFlow()"); pg.wait_for_timeout(300)
    pg.select_option('#run-distance', 'shape'); pg.wait_for_timeout(300)
with sync_playwright() as p:
    b = p.chromium.launch()
    for label, (val, step) in NOW.items():
        ctx, pg, errs = page(b, 390, 844, seed=False)
        pick_shape(pg)
        check(label + ': the goal is picked and the race fields are hidden', pg.evaluate("runPlan.distance") == 'shape' and pg.is_visible('#runShape') and not pg.is_visible('#run-race-date') and not pg.is_visible('#run-current'))
        check(label + ': the question reads What can you run right now without stopping?', pg.inner_text('#shapeNowQ') == 'What can you run right now without stopping?')
        check(label + ': four choices', pg.evaluate("[...document.querySelectorAll('#shapeNowPills button')].map(b=>b.textContent)") == list(NOW.keys()))
        check(label + ': days a week offers 2 to 5', pg.evaluate("[...document.querySelectorAll('#shapeDaysPills button')].map(b=>b.textContent)") == ['2', '3', '4', '5'])
        pg.click('#shapeNowPills button:has-text("%s")' % label); pg.wait_for_timeout(200)
        pg.click('#shapeDaysPills button:has-text("4")'); pg.wait_for_timeout(200)
        rp = pg.evaluate("runPlan")
        check(label + ': stored in the run plan entry, start is this Monday', rp['current'] == val and rp['daysPerWeek'] == 4 and rp['shapeStart'] == '2026-11-16' and not rp.get('raceDate'), rp)
        check(label + ': week 1 starts at step %d' % step, pg.evaluate("shapePlan(1)[0].step") == step)
        msg = pg.inner_text('#shapeMsg'); free = pg.evaluate("shapePlan(1)[0].free"); n = min(4, free)
        check(label + ': the setup says how many runs a week', msg == pg.evaluate("shapeRunsMsg(shapePlan(1)[0].free,4)") and (' %d run' % n) in msg, msg)
        sched = pg.inner_text('#runSchedule')
        check(label + ': the schedule shows four weeks in minutes, no pace', sched.count('Week ') == 4 and 'min' in sched and 'per mi' not in sched and ' mi ' not in sched, sched[:120])
        check(label + ': no dash or exclamation mark in the setup or schedule', not bad(pg.inner_text('#runShape') + sched + pg.inner_text('#runFlags')))
        go(pg, 'running')
        pr = pg.evaluate("plannedRunToday()")
        card = pg.inner_text('#runTodayCard')
        if pr:
            check(label + ': the Run tab card shows today\'s run and Log it', pr['title'] in card and 'Log it' in card and 'Easy. You can talk in full sentences.' in card, card)
        else:
            check(label + ': no run today, so the Run tab card offers Log a run', 'Log a run' in card, card)
        check(label + ': the Run tab names the plan', pg.inner_text('#runPlanBtn') == 'Run plan and full schedule' and 'RUN PLAN, WEEK 1' in pg.inner_text('#runBaseSum').upper())
        go(pg, 'today')
        nx = pg.evaluate("nextPlannedRun()")
        tiles = pg.inner_text('#tbStats').upper()
        check(label + ': Today shows the next run in minutes', nx and ('%d MIN' % nx['mins']) in tiles and ('LONGER RUN' in tiles or 'EASY RUN' in tiles), tiles)
        pg.reload(); pg.wait_for_timeout(1500)
        check(label + ': survives a reload', pg.evaluate("shapeOn()&&runPlan.current") == val and pg.evaluate("document.getElementById('runForm').classList.contains('shape')"))
        data = json.loads(pg.evaluate("JSON.stringify(buildBackupData())"))
        check(label + ': the backup carries the start date', data['runPlan'].get('shapeStart') == '2026-11-16' and data['runPlan'].get('distance') == 'shape')
        check(label + ': no page errors', not errs, errs[:2])
        ctx.close()
        if label == 'Not yet':
            # Restore on a fresh phone.
            ctx, pg, errs = page(b, 390, 844, seed=False)
            pg.evaluate("d=>applyBackupData(d)", data); pg.wait_for_timeout(500)
            check('restore: the shape plan comes back', pg.evaluate("shapeOn()&&runPlan.shapeStart") == '2026-11-16' and pg.evaluate("shapePlan(1)[0].step") == 1)
            ctx.close()
    # Feel: a week logged Hard repeats its step; no feel moves up.
    ctx, pg, errs = page(b, 390, 844, seed=False)
    pick_shape(pg)
    pg.evaluate("runPlan.shapeStart='2026-11-09';persistRunPlan()")
    check('feel: with no feel logged, week 2 moves up', pg.evaluate("shapePlan(2).map(w=>w.step)") == [1, 2])
    pg.evaluate("runLogs['2026-11-10']={miles:1,secs:1200,feel:9};runLogs['2026-11-12']={miles:1,secs:1200,feel:9};persistRunLogs()")
    check('feel: last week averaged Hard, so the step repeats', pg.evaluate("shapePlan(2).map(w=>w.step)") == [1, 1])
    pg.evaluate("runLogs['2026-11-12'].feel=3")
    check('feel: Hard and Easy average Okay, so it moves up', pg.evaluate("shapePlan(2).map(w=>w.step)") == [1, 2])
    # Back to a race distance: the race form returns.
    pg.select_option('#run-distance', '5k'); pg.wait_for_timeout(300)
    check('picking a race again shows the race fields and drops the plan', pg.is_visible('#run-race-date') and not pg.is_visible('#runShape') and not pg.evaluate("shapeOn()"))
    check('feel: no page errors', not errs, errs[:2])
    ctx.close()
    # An existing race profile: nothing changes.
    ctx, pg, errs = page(b, 390, 844)
    pg.evaluate("runPlan=Object.assign(runPlan,{raceDate:'2027-03-14',distance:'half',daysPerWeek:4,current:12,peak:28,longDow:5,level:'casual'});persistRunPlan()")
    pg.reload(); pg.wait_for_timeout(1500)
    d0 = stored(pg); race0 = pg.evaluate("JSON.stringify(plannedRunToday())")
    for t in ['today', 'training', 'running', 'calendar']: go(pg, t)
    pg.evaluate("toggleRunPlanWrap()"); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(1500)
    check('race profile: storage byte for byte identical', stored(pg) == d0)
    check('race profile: same planned run, race form shown, no shape', pg.evaluate("JSON.stringify(plannedRunToday())") == race0 and not pg.evaluate("shapeOn()") and pg.evaluate("runPlan.shapeStart") is None)
    check('race profile: the plan button reads as before', pg.inner_text('#runPlanBtn') == 'Race plan and full schedule')
    check('race profile: no page errors', not errs, errs[:2])
    ctx.close()
    # Someone who never picks the goal.
    ctx, pg, errs = page(b, 390, 844)
    d0 = stored(pg)
    go(pg, 'running'); go(pg, 'today')
    pg.reload(); pg.wait_for_timeout(1500)
    check('no goal: storage byte for byte identical', stored(pg) == d0)
    check('no goal: no shape plan and no start date', not pg.evaluate("shapeOn()") and pg.evaluate("runPlan.shapeStart") is None)
    old = json.load(open(os.path.join(HERE, '..', 'fixtures', 'block-complete-backup.json')))
    check('the old backup has no start date', 'shapeStart' not in json.dumps(old.get('runPlan') or {}))
    pg.evaluate("d=>applyBackupData(d)", old); pg.wait_for_timeout(500)
    check('an old backup restores with no plan', pg.evaluate("Object.keys(sessions).length") > 0 and not pg.evaluate("shapeOn()"))
    check('no goal: no page errors', not errs, errs[:2])
    ctx.close()
    b.close()
sys.exit(1 if done() else 0)
