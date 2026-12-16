"""8.88 onboarding run goal, EZ bar start, neutral notes. In the setup screen (A few quick questions), Yes to Do you
run or do cardio? offers Just getting in shape, Train for a race and Just track my runs. Shape asks the Run tab's two
questions and builds the same plan; race asks the old wizard's race questions and builds the race plan; track (the
default) is what Yes did in 8.87. No and the Skip setup path store exactly what 8.87 stored (baselines/t889_*.json were
saved from the 8.87 build). The EZ bar lifts start at the empty EZ bar on new plans only; an existing profile still
reads 45 lbs and stays byte for byte identical. The two notes read neutrally. An old backup restores."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
DUMP = "JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]))"
# Navigation, the page's first load time (milliseconds, moves between runs) and the new 8.88 flag.
SKIP = ('monk_mode_last_tab_v1', 'monk_mode_last_day_v1', 'monk_backup_nudge_v1')
def stored(pg, extra=()): return [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in SKIP + tuple(extra)]
def bad(t): return re.search(r'[‐-―!]| - |NaN|undefined', t)
def fresh(b):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.goto(URL); pg.wait_for_timeout(2000)
    pg.click('#introNext'); pg.wait_for_timeout(300); pg.click('#introNext'); pg.wait_for_timeout(300)
    pg.click('#introStory button:has-text("Set up my week")'); pg.wait_for_timeout(600)
    return ctx, pg, errs
def setup(pg, cardio=None, days='3 days'):
    pg.click('#onbFlowScreen1 button:has-text("Get started")'); pg.wait_for_timeout(500)
    pg.click('#onbFlowLiftDaysPills button:has-text("%s")' % days)
    if cardio is not None: pg.click('#onbFlowCardio' + ('Yes' if cardio else 'No')); pg.wait_for_timeout(200)
def finish(pg):
    pg.click('#onbFlowScreen2 button:has-text("Next")'); pg.wait_for_timeout(700)
    pg.click('#onbFlowScreen3 button:has-text("Start lifting")'); pg.wait_for_timeout(1500)
def goals(pg): return pg.evaluate("[...document.querySelectorAll('#onbRunGoalPills button')].map(b=>b.textContent+(b.classList.contains('on')?' on':''))")
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- the three choices ----------
    ctx, pg, errs = fresh(b); setup(pg)
    check('the running goal is hidden until Yes', not pg.is_visible('#onbRunGoalWrap'))
    pg.click('#onbFlowCardioNo'); pg.wait_for_timeout(150)
    check('No shows no running goal', not pg.is_visible('#onbRunGoalWrap'))
    pg.click('#onbFlowCardioYes'); pg.wait_for_timeout(150)
    check('Yes offers the three choices, Just track my runs chosen', pg.is_visible('#onbRunGoalWrap') and goals(pg) == ['Just getting in shape', 'Train for a race', 'Just track my runs on'], goals(pg))
    check('the question reads What do you want from running?', pg.inner_text('#onbRunGoalQ') == 'What do you want from running?')
    ctx.close()
    for label, (val, step) in {'Not yet': (0, 1), 'About 5 minutes': (5, 4), '20 minutes or more': (20, 7)}.items():
        ctx, pg, errs = fresh(b); setup(pg, True)
        pg.click('#onbRunGoalPills button:has-text("Just getting in shape")'); pg.wait_for_timeout(150)
        more = pg.inner_text('#onbRunGoalMore')
        check(label + ': shape asks the two questions', 'What can you run right now without stopping?' in more and 'Days a week' in more and all(x in more for x in ['Not yet', 'About 5 minutes', 'About 10 minutes', '20 minutes or more']), more)
        pg.click('#onbRunGoalMore button:has-text("%s")' % label); pg.click('#onbRunGoalMore button:text-is("4")'); pg.wait_for_timeout(150)
        check(label + ': no dash or exclamation mark', not bad(pg.inner_text('#onbFlowScreen2')))
        finish(pg)
        rp = pg.evaluate("runPlan")
        check(label + ': builds the Run tab plan', pg.evaluate("shapeOn()") and rp['current'] == val and rp['daysPerWeek'] == 4 and rp['shapeStart'] == '2026-11-16' and not rp.get('raceDate'), rp)
        check(label + ': week 1 is step %d' % step, pg.evaluate("shapePlan(1)[0].step") == step)
        check(label + ': running is on', pg.evaluate("runningEnabled"))
        pg.evaluate("document.querySelectorAll('#aboutIntro,.settings-modal-overlay').forEach(m=>m.style.display='none')"); go(pg, 'running')
        check(label + ': the Run tab shows the plan', 'RUN PLAN, WEEK 1' in pg.inner_text('#runBaseSum').upper())
        pg.reload(); pg.wait_for_timeout(1500)
        check(label + ': survives a reload', pg.evaluate("shapeOn()&&runPlan.current") == val)
        check(label + ': the old wizard does not open', pg.evaluate("getComputedStyle(onbWizard).display") == 'none')
        check(label + ': no page errors', not errs, errs[:2]); ctx.close()
    # race
    ctx, pg, errs = fresh(b); setup(pg, True)
    pg.click('#onbRunGoalPills button:has-text("Train for a race")'); pg.wait_for_timeout(150)
    more = pg.inner_text('#onbRunGoalMore')
    check('race asks the race questions', 'Roughly how many miles a week are you running right now?' in more and 'Race Date' in more and 'What distance are you racing?' in more, more)
    pg.fill('#onbFlowRaceDate', '2026-11-01'); pg.wait_for_timeout(150)
    check('race: a past date says so', pg.inner_text('#onbFlowRaceHint') == 'Pick today or a later date.')
    pg.fill('#onbFlowRaceDate', '2027-04-18'); pg.click('#onbRunGoalMore button:has-text("10 to 20 mi")'); pg.click('#onbRunGoalMore button:has-text("10K")'); pg.wait_for_timeout(150)
    check('race: no dash or exclamation mark', not bad(pg.inner_text('#onbFlowScreen2')))
    finish(pg)
    rp = pg.evaluate("runPlan")
    check('race: builds the race plan', rp['raceDate'] == '2027-04-18' and rp['distance'] == '10k' and rp['current'] == 15 and pg.evaluate("raceActive()") and not pg.evaluate("shapeOn()"), rp)
    check('race: no page errors', not errs, errs[:2]); ctx.close()
    # race with no date: nothing is built, same as track
    ctx, pg, errs = fresh(b); setup(pg, True)
    pg.click('#onbRunGoalPills button:has-text("Train for a race")'); finish(pg)
    check('race with no date builds no plan', not pg.evaluate("runPlan.raceDate") and not pg.evaluate("shapeOn()"))
    ctx.close()
    # ---------- unchanged paths: exactly what 8.87 stored ----------
    for nm in ['no', 'yes', 'none']:
        ctx, pg, errs = fresh(b); setup(pg, {'no': False, 'yes': True, 'none': None}[nm])
        if nm == 'yes': pg.click('#onbRunGoalPills button:has-text("Just track my runs")')
        finish(pg)
        s = stored(pg, ('monk_ez_start_v1',))
        check('setup %s: storage as in 8.87 apart from the new EZ bar flag' % nm, baseline('t889_setup_%s' % nm, s) == s)
        check('setup %s: the new plan gets the EZ bar flag' % nm, pg.evaluate("localStorage.getItem('monk_ez_start_v1')") == '1')
        check('setup %s: no page errors' % nm, not errs, errs[:2]); ctx.close()
    ctx, pg, errs = fresh(b)
    pg.click('#onbFlowScreen1 button:has-text("Skip setup")'); pg.wait_for_timeout(1200)
    check('Skip setup opens the old wizard as before', pg.evaluate("getComputedStyle(onbWizard).display") != 'none')
    pg.evaluate("onbPick('days',3);onbNext();['squat','bench','ohp'].forEach(k=>onbSetMaxMode(k,'skip'));onbNext();onbPickRunHow('little');onbNext();onbPick('mileage','0-10');onbNext();onbNext();onbNext()"); pg.wait_for_timeout(1200)
    s = stored(pg)
    check('Skip setup: storage byte for byte as in 8.87, no EZ bar flag', baseline('t889_skip', s) == s and pg.evaluate("localStorage.getItem('monk_ez_start_v1')") is None)
    check('Skip setup: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- EZ bar start ----------
    ctx, pg, errs = fresh(b); setup(pg); finish(pg)
    ez = pg.evaluate("['EZ Bar Curl','EZ Bar Skull Crusher','EZ Bar Seated Curl','EZ Bar Spider Curl'].map(n=>{var e=Object.assign({},EXERCISES.filter(x=>x.name==='EZ Bar Curl')[0],{name:n,id:'ezt-'+n});var s=starterWeight({name:n,id:'x'});return s&&[s.w,s.text]})")
    check('new plan: EZ bar lifts start at the empty EZ bar, 20 lbs', all(x and x[0] == 20 and x[1] == 'Start with the empty EZ bar, 20 lbs.' for x in ez), ez)
    sq = pg.evaluate("(s=>s&&[s.w,s.text])(starterWeight({name:'Barbell Squat',id:'x'}))")
    check('new plan: the barbell squat still starts at the 45 lb bar', sq == [45, 'Start with the empty bar, 45 lbs.'], sq)
    # 8.94 (asked for): with no history the box stays blank, so the card no longer fills in the empty bar.
    fa = pg.evaluate("(()=>{var e=buildSession('fb-a',0).list.filter(x=>x.name==='EZ Bar Curl')[0];return e?paTarget(e).weight:'missing'})()")
    check('new plan: Full Body A EZ Bar Curl starts blank, no guessed weight', fa is None, fa)
    data = json.loads(pg.evaluate("JSON.stringify(buildBackupData())"))
    check('the backup carries the EZ bar flag', data['sessionPrefs'].get('ez') is True)
    check('EZ: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- an existing profile ----------
    ctx, pg, errs = page(b, 390, 844)
    d0 = [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in SKIP[:2]]
    old = pg.evaluate("(s=>s&&[s.w,s.text])(starterWeight({name:'EZ Bar Curl',id:'x'}))")
    check('existing profile: the EZ bar curl still reads the 45 lb bar', old == [45, 'Start with the empty bar, 45 lbs.'], old)
    for t in ['today', 'training', 'running', 'info']: go(pg, t)
    pg.reload(); pg.wait_for_timeout(1500)
    check('existing profile: storage byte for byte identical', [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in SKIP[:2]] == d0)
    check('existing profile: no EZ bar flag, setup not shown', pg.evaluate("localStorage.getItem('monk_ez_start_v1')") is None and pg.evaluate("getComputedStyle(onbFlow).display") == 'none')
    notes = pg.evaluate("[EXERCISES.filter(e=>e.id==='incline-bb-bench')[0].note, EXERCISES.filter(e=>e.id==='straight-arm-pd')[0].note]")
    check('the incline bench note reads neutrally', 'most visible' not in notes[0] and 'built chest' not in notes[0] and 'top of the chest' in notes[0] and not bad(notes[0]), notes[0])
    check('the straight arm pulldown note reads neutrally', 'V taper' not in notes[1] and 'waist' not in notes[1] and 'lats' in notes[1] and not bad(notes[1]), notes[1])
    check('Arnold names kept', pg.evaluate("SPLIT_TEMPLATES.arnold.label") == 'Arnold Split' and pg.evaluate("EXERCISES.some(e=>e.name==='Dumbbell Arnold Press')"))
    oldb = json.load(open(os.path.join(HERE, '..', 'fixtures', 'block-complete-backup.json')))
    pg.evaluate("d=>applyBackupData(d)", oldb); pg.wait_for_timeout(500)
    check('an old backup restores, no EZ bar flag', pg.evaluate("Object.keys(sessions).length") > 0 and not pg.evaluate("ezStart"))
    check('existing profile: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
