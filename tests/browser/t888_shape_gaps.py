"""8.87 run plan gaps for the "Just getting in shape" goal. 1) The plan header reads as goal wording while the goal
is picked and goes back to Race plan and Build to race day for a race. 2) Onboarding's race question offers Just
getting in shape with the same two questions and builds the same plan; every other onboarding path stores exactly
what 8.86 stored (baselines/t888_onb_*.json were saved from the 8.86 build). 3) The week calendar shows shape runs on
their planned days in the race plan run style. An existing race profile stays byte for byte identical, a no goal
profile is unchanged and an old backup restores."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
DUMP = "JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]))"
NAV = ('monk_mode_last_tab_v1', 'monk_mode_last_day_v1')
FRESH = "localStorage.setItem('monk_onboarded_v1','1');" + SEEN
def stored(pg): return [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in NAV]
def bad(t): return re.search(r'[‐-―!]| - |NaN|undefined', t)
def hdr(pg): return pg.evaluate("[runPlanLabel.textContent.toUpperCase(), runPlanTitle.innerHTML.replace(/<br>/g,' ').replace(/<[^>]+>/g,'').toUpperCase()]")
def wizard(b):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(FRESH); pg.goto(URL); pg.wait_for_timeout(1200)
    pg.evaluate("onb={};onbSaveDraft();openOnboardingWizard();onbPick('days',4);onbNext();['squat','bench','ohp'].forEach(k=>onbSetMaxMode(k,'skip'));onbNext()"); pg.wait_for_timeout(300)
    return ctx, pg, errs
def screens(pg):
    return pg.evaluate("[onb.step,onbTitle.innerText,onbSub.innerText,onbStepLabel.innerText]")
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- 1) header ----------
    ctx, pg, errs = page(b, 390, 844, seed=False)
    pg.evaluate("openRaceFlow()"); pg.wait_for_timeout(300)
    check('header: race wording before the goal is picked', hdr(pg) == ['RACE PLAN', 'BUILD TO RACE DAY'], hdr(pg))
    pg.select_option('#run-distance', 'shape'); pg.wait_for_timeout(300)
    check('header: goal wording with Just getting in shape', hdr(pg) == ['RUN PLAN', 'GET IN SHAPE'], hdr(pg))
    pg.reload(); pg.wait_for_timeout(1500)
    check('header: goal wording after a reload', hdr(pg) == ['RUN PLAN', 'GET IN SHAPE'], hdr(pg))
    pg.evaluate("toggleRunPlanWrap()"); pg.wait_for_timeout(300)
    pg.select_option('#run-distance', '10k'); pg.wait_for_timeout(300)
    check('header: a race distance brings the race wording back', hdr(pg) == ['RACE PLAN', 'BUILD TO RACE DAY'] and pg.evaluate("document.getElementById('runPlanTitle').innerHTML") == 'BUILD TO<br><span class="accent-word">RACE DAY</span>', hdr(pg))
    check('header: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- 3) calendar ----------
    ctx, pg, errs = page(b, 390, 844)
    pg.evaluate("openRaceFlow()"); pg.wait_for_timeout(300); pg.select_option('#run-distance', 'shape'); pg.wait_for_timeout(300)
    pg.evaluate("goTab('info');goSec('overview')"); pg.wait_for_timeout(500)
    cells = pg.evaluate("[...document.querySelectorAll('#weekCalendar .cal-day')].map(d=>{var r=d.querySelector('.cal-run');return r?[r.className,r.innerText]:null})")
    want = pg.evaluate("[0,1,2,3,4,5,6].map(i=>{var r=shapeRunOn(addDays(addDays(startOfToday(),-mondayIndex(startOfToday())),i));return r?r.title:null})")
    check('calendar: a run on each planned day and none on the others', [c and c[1].split('\n')[-1] for c in cells] == want and sum(1 for c in want if c) == pg.evaluate("shapePlan(1)[0].runs.length"), [cells, want])
    check('calendar: the race plan run style (cal-run, Run tag), not the race day style', all(c[0] == 'cal-run' and c[1].startswith('Run\n') for c in cells if c))
    check('calendar: the longer run is there', any(c and 'Longer run, about' in c[1] for c in cells))
    check('calendar: no run on a heavy legs day', all(not cells[i] for i in range(7) if pg.evaluate("activeSplit().week[%d]" % i) in ('lower-a', 'lower-b', 'legs', 'lower')))
    check('calendar: the note says run plan', 'your run plan' in pg.inner_text('#calNote') if pg.query_selector('#calNote') else True)
    nx = pg.evaluate("[...document.querySelectorAll('#weekCalendar .cal-run')].map(e=>e.innerText).join(' ')")
    check('calendar: no dash or exclamation mark', not bad(nx), nx)
    pg.evaluate("document.getElementById('run-distance').value='half';onRunInput();renderWeekCalendar()"); pg.wait_for_timeout(300)
    check('calendar: back to a race, the shape runs are gone', 'about 21 min' not in pg.inner_text('#weekCalendar'))
    check('calendar: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- 2) onboarding with the goal ----------
    for label, (val, step) in {'Not yet': (0, 1), 'About 10 minutes': (10, 5)}.items():
        ctx, pg, errs = wizard(b)
        pg.click('#onbBody .onb-choice:has-text("A little")'); pg.wait_for_timeout(150)
        pg.evaluate("onbNext();onbPick('mileage','0-10');onbNext()"); pg.wait_for_timeout(200)
        rc = pg.evaluate("[...document.querySelectorAll('#onbBody .onb-choice')].map(e=>e.textContent)")
        check(label + ': the race question offers Just getting in shape third', rc == ['Skip', 'Yes, add a race date', 'Just getting in shape'], rc)
        pg.click('#onbBody .onb-choice:has-text("Just getting in shape")'); pg.wait_for_timeout(200)
        body = pg.inner_text('#onbBody')
        check(label + ': the same two questions', 'What can you run right now without stopping?' in body and 'Days a week' in body, body)
        check(label + ': four choices and days 2 to 5', all(x in body for x in ['Not yet', 'About 5 minutes', 'About 10 minutes', '20 minutes or more']) and pg.evaluate("[...document.querySelectorAll('#onbBody .onb-rundays .liftdays-btn')].map(e=>e.textContent)") == ['2', '3', '4', '5'])
        check(label + ': Next waits for an answer', pg.evaluate("onbNextBtn.disabled"))
        pg.click('#onbBody .onb-choice:has-text("%s")' % label); pg.wait_for_timeout(150)
        pg.click('#onbBody .onb-rundays .liftdays-btn:has-text("4")'); pg.wait_for_timeout(150)
        check(label + ': answered, Next is on and the steps do not grow', not pg.evaluate("onbNextBtn.disabled") and pg.evaluate("onbSteps().join()") == 'days,maxes,runs,mileage,race,done')
        check(label + ': no dash or exclamation mark in the step', not bad(pg.inner_text('#onbBody')))
        pg.evaluate("onbNext()"); pg.wait_for_timeout(200)
        sm = pg.inner_text('#onbBody')
        check(label + ': the summary names the goal', 'Just getting in shape. Up to 4 easy runs a week, in minutes. No race.' in sm and not bad(sm), sm)
        pg.evaluate("onbNext()"); pg.wait_for_timeout(800)
        rp = pg.evaluate("runPlan")
        check(label + ': builds the same plan the Run tab builds', pg.evaluate("shapeOn()") and rp['current'] == val and rp['daysPerWeek'] == 4 and rp['shapeStart'] == '2026-11-16' and not rp.get('raceDate'), rp)
        check(label + ': week 1 starts at step %d' % step, pg.evaluate("shapePlan(1)[0].step") == step)
        check(label + ': running on, 4 a week on the tally', pg.evaluate("JSON.stringify(loadRunBase())").startswith('{"on":true,"perWeek":4'))
        go(pg, 'running')
        check(label + ': the Run tab shows the plan', 'RUN PLAN, WEEK 1' in pg.inner_text('#runBaseSum').upper() and hdr(pg) == ['RUN PLAN', 'GET IN SHAPE'])
        pg.reload(); pg.wait_for_timeout(1500)
        check(label + ': survives a reload', pg.evaluate("shapeOn()&&runPlan.current") == val)
        check(label + ': no page errors', not errs, errs[:2]); ctx.close()
    # ---------- everyone else's onboarding: exactly what 8.86 stored ----------
    PATHS = {
        'skip': "onbPickRunHow('little');onbNext();onbPick('mileage','0-10');onbNext();onbNext();",
        'race': "onbPickRunHow('regular');onbNext();onbPick('mileage','10-20');onbNext();onbPick('race',true);onbSetRaceDate('2027-04-18');onbNext();onbPick('distance','half');onbNext();",
        'notnow': "onbPickRunHow('no');onbNext();",
    }
    for nm, js in PATHS.items():
        ctx, pg, errs = wizard(b)
        seen = []
        for part in js.split(';'):
            if part: pg.evaluate(part); seen.append(screens(pg))
        pg.evaluate("onbNext()"); pg.wait_for_timeout(800)
        s = stored(pg)
        check('onboarding %s: every screen reads as in 8.86' % nm, baseline('t888_onb_%s_screens' % nm, seen) == seen, seen[-1])
        # The backup nudge stores the page's first load time in milliseconds, which moves between runs.
        def same(x): return [kv for kv in x if kv[0] != 'monk_backup_nudge_v1']
        check('onboarding %s: storage byte for byte as in 8.86 (load time stamp aside)' % nm, same(baseline('t888_onb_%s' % nm, s)) == same(s))
        check('onboarding %s: no shape plan' % nm, not pg.evaluate("shapeOn()") and pg.evaluate("runPlan.shapeStart") is None)
        check('onboarding %s: no page errors' % nm, not errs, errs[:2]); ctx.close()
    # ---------- an existing race profile ----------
    ctx, pg, errs = page(b, 390, 844)
    pg.evaluate("runPlan=Object.assign(runPlan,{raceDate:'2027-03-14',distance:'half',daysPerWeek:4,current:12,peak:28,longDow:5,level:'casual'});persistRunPlan()")
    pg.reload(); pg.wait_for_timeout(1500)
    d0 = stored(pg); cal0 = pg.evaluate("JSON.stringify(calRunCells(addDays(startOfToday(),-mondayIndex(startOfToday()))))")
    for t in ['today', 'training', 'running', 'calendar', 'info']: go(pg, t)
    pg.evaluate("goSec('overview');toggleRunPlanWrap()"); pg.wait_for_timeout(300)
    check('race profile: race header', hdr(pg) == ['RACE PLAN', 'BUILD TO RACE DAY'], hdr(pg))
    check('race profile: calendar runs in miles as before', '"race":false' in cal0 and 'mi' in cal0 and 'min"' not in cal0, cal0)
    pg.reload(); pg.wait_for_timeout(1500)
    check('race profile: storage byte for byte identical', stored(pg) == d0)
    check('race profile: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- no goal, and an old backup ----------
    ctx, pg, errs = page(b, 390, 844)
    d0 = stored(pg)
    for t in ['running', 'info', 'today']: go(pg, t)
    pg.reload(); pg.wait_for_timeout(1500)
    check('no goal: storage byte for byte identical', stored(pg) == d0)
    check('no goal: no shape runs on the calendar, race header', not pg.evaluate("shapeOn()") and hdr(pg) == ['RACE PLAN', 'BUILD TO RACE DAY'])
    old = json.load(open(os.path.join(HERE, '..', 'fixtures', 'block-complete-backup.json')))
    pg.evaluate("d=>applyBackupData(d)", old); pg.wait_for_timeout(500)
    check('an old backup restores with no shape plan', pg.evaluate("Object.keys(sessions).length") > 0 and not pg.evaluate("shapeOn()"))
    check('no goal: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
