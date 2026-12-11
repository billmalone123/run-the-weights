"""8.91 Start easy, Release A of PROPOSAL_beginner_path.md. Get back in shape is a new onboarding goal (food math on
maintain, stored goal id monk_goal_id_v1) that preselects Start easy, 3 days and sets the new beginner flag
monk_beginner_start_v1. Not yet in the new onboarding also sets the flag. With the flag on, the day picker (onboarding
and Change plan) offers Start easy, 3 days: new template full-body-easy, new days fbe-a, fbe-b, fbe-c. Dumbbell and
machine lifts, nothing under 8 reps, 2 sets in weeks 1 to 4, no empty bar line, a short form cue for the first 3
sessions of a lift, and after 4 weeks a one time Ready for the barbell card with Swap and Not yet. The lifts follow
the equipment choice. Nothing is keyed on the stored liftExperience. Existing profiles stay byte for byte identical;
an old backup restores with the flag off."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
DUMP = "JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]))"
SKIP = ('monk_mode_last_tab_v1', 'monk_mode_last_day_v1', 'monk_backup_nudge_v1')
NEW = ('monk_beginner_start_v1', 'monk_goal_id_v1', 'monk_barbell_offer_v1')
def key(pg, k): return pg.evaluate("localStorage.getItem('%s')" % k)
def bad(t): return re.search(r'[‐-―!]| - |NaN|undefined', t)
def fresh(b):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.goto(URL); pg.wait_for_timeout(2000)
    pg.click('#introNext'); pg.wait_for_timeout(300); pg.click('#introNext'); pg.wait_for_timeout(300)
    pg.click('#introStory button:has-text("Set up my week")'); pg.wait_for_timeout(600)
    pg.click('#onbFlowScreen1 button:has-text("Get started")'); pg.wait_for_timeout(500)
    return ctx, pg, errs
def finish(pg):
    pg.click('#onbFlowScreen2 button:has-text("Next")'); pg.wait_for_timeout(700)
    pg.click('#onbFlowScreen3 button:has-text("Start lifting")'); pg.wait_for_timeout(1500)
def days(pg): return pg.evaluate("[...document.querySelectorAll('#onbFlowLiftDaysPills .plan-days-n')].map(b=>b.textContent+(b.parentNode.classList.contains('on')?' on':''))")
def goal(pg, g): pg.click('#onbFlowGoalPills button:has-text("%s")' % g); pg.wait_for_timeout(150)
def lists(pg): return pg.evaluate("splitDayIds().map(d=>programmedDayExercises(d).map(e=>activeVariant(e)))")
FULL = [['Deep Goblet Squat', 'Dumbbell Bench Press', 'Diverging Low Row', 'Face Pulls', 'Plank'],
        ['Dumbbell RDL', 'Machine Chest Press', 'Lat Pulldown Machine', 'Dumbbell Lateral Raise', 'Dumbbell Curl'],
        ['Leg Press Machine', 'Shoulder Press Machine', 'Seated Cable Row', 'Leg Curl Machine', 'Tricep Rope Pushdown']]
# Every lift of the plan, weeks 1 to 4: [name, sets, low reps, target message, equipment ok]
PLAN = """[0,1,2,3].map(w=>{setTrainWeek(w);return splitDayIds().map(d=>programmedDayExercises(d).map(e=>[activeVariant(e),setsFor(e.id),
  (logTypeOf(e)==='timed'?timedRange(e):e.repRange)[0],String((paTarget(e)||{}).msg||''),canDoName(activeVariant(e)),nameEquip(activeVariant(e))]))})"""
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- Get back in shape ----------
    ctx, pg, errs = fresh(b)
    check('default: no Start easy in the day picker, 4 days on', days(pg) == ['3 days', '4 days on', '5 days', '6 days'], days(pg))
    gl = pg.evaluate("[...document.querySelectorAll('#onbFlowGoalPills button')].map(b=>b.textContent)")
    check('Get back in shape is a goal choice', 'Get back in shape' in gl, gl)
    goal(pg, 'Get back in shape')
    check('Get back in shape: Start easy, 3 days offered first and preselected', days(pg) == ['Start easy, 3 days on', '3 days', '4 days', '5 days', '6 days'], days(pg))
    line = pg.inner_text('#onbFlowLiftDaysPills .plan-days-opt.on')
    check('Start easy reads Full body each time', 'Full body each time.' in line, line)
    check('Get back in shape: no dash or exclamation mark', not bad(pg.inner_text('#onbFlowScreen2')))
    finish(pg)
    check('shape: the plan is Start easy', pg.evaluate("activeSplitId") == 'full-body-easy' and pg.evaluate("liftDaysPerWeek") == 3)
    check('shape: the beginner flag and the goal id are stored', key(pg, 'monk_beginner_start_v1') == '1' and key(pg, 'monk_goal_id_v1') == 'shape')
    check('shape: food math on maintain', pg.evaluate("goalMode") == 'maintain')
    check('shape: the stored experience answer is untouched', key(pg, 'monk_lift_experience_v1') is None)
    check('shape: Full gym day lists', lists(pg) == FULL, lists(pg))
    plan = pg.evaluate(PLAN)
    flat = [x for w in plan for d in w for x in d]
    check('weeks 1 to 4: 2 sets on every lift', all(x[1] == 2 for x in flat), [x for x in flat if x[1] != 2][:3])
    check('weeks 1 to 4: nothing under 8 reps', all(x[2] >= 8 for x in flat), [x for x in flat if x[2] < 8][:3])
    check('no barbell and no empty bar line', all(x[5] != 'barbell' and 'empty bar' not in x[3] and '45' not in x[3] for x in flat), [x for x in flat if x[5] == 'barbell' or 'empty bar' in x[3]][:3])
    pg.evaluate("setTrainWeek(0)")
    # form cue
    cue = pg.evaluate("easyCue(EX_BY_ID['goblet-squat-b'])")
    check('a short form cue on the first sessions', cue == pg.evaluate("formLib(EX_BY_ID['goblet-squat-b']).cues[0]") and len(cue) < 60, cue)
    pg.evaluate("document.querySelectorAll('#aboutIntro,.settings-modal-overlay').forEach(m=>m.style.display='none')")
    go(pg, 'training'); pg.evaluate("switchDay('fbe-a');renderPlanActive()"); pg.wait_for_timeout(400)
    pc = pg.evaluate("(document.getElementById('paCue')||{}).textContent||''")
    check('the card shows the form cue', pc.startswith('Form') and cue in pc, pc)
    pg.evaluate("""(()=>{var id='goblet-squat-b';sessions[id]=sessions[id]||[];['2026-11-02','2026-11-09','2026-11-16'].forEach((d,i)=>sessions[id].push({d:d,week:0,weight:20,reps:12,s1:{w:20,r:12},s2:{w:20,r:12}}))})()""")
    check('after 3 sessions of that lift the cue is gone', pg.evaluate("easyCue(EX_BY_ID['goblet-squat-b'])") == '' and pg.evaluate("easyCue(EX_BY_ID['db-bench'])") != '')
    # barbell card
    check('weeks 1 to 4: no barbell card', all(pg.evaluate("setTrainWeek(%d),barbellOfferHTML()" % w) == '' for w in range(4)))
    pg.evaluate("setTrainWeek(4);renderPlanActive()"); pg.wait_for_timeout(300)
    bb = pg.evaluate("(document.getElementById('bbOffer')||{}).innerText||''")
    check('after 4 weeks: Ready for the barbell, with Swap and Not yet', 'Ready for the barbell?' in bb and 'Swap' in bb and 'Not yet' in bb and 'Deep Goblet Squat for Barbell Squat' in bb and not bad(bb), bb)
    before = pg.evaluate(DUMP)
    pg.evaluate("renderPlanActive();renderDaySections()")
    check('nothing changes without a tap', pg.evaluate(DUMP) == before and pg.evaluate("activeVariant(EX_BY_ID['goblet-squat-b'])") == 'Deep Goblet Squat')
    pg.click('#bbOffer button:has-text("Swap")'); pg.wait_for_timeout(400)
    sw = pg.evaluate("['goblet-squat-b','db-bench','db-rdl'].map(i=>activeVariant(EX_BY_ID[i]))")
    check('Swap moves the three lifts to the barbell', sw == ['Barbell Squat', 'Flat Barbell Bench Press', pg.evaluate("EX_BY_ID.rdl.name")], sw)
    check('Swap: the card is gone and the answer kept', pg.evaluate("!document.getElementById('bbOffer')") and key(pg, 'monk_barbell_offer_v1') == 'swap')
    check('Swap: the other lifts stay', pg.evaluate("activeVariant(EX_BY_ID['leg-press'])") == 'Leg Press Machine')
    data = json.loads(pg.evaluate("JSON.stringify(buildBackupData())"))
    sp = data['sessionPrefs']
    check('the backup carries the flag, the goal id and the answer', sp.get('beg') is True and sp.get('gid') == 'shape' and sp.get('bbo') == 'swap', sp)
    pg.reload(); pg.wait_for_timeout(1500)
    check('reload: plan, flag, goal id and answer stay', pg.evaluate("activeSplitId") == 'full-body-easy' and pg.evaluate("beginnerStart") and pg.evaluate("goalId") == 'shape' and pg.evaluate("barbellOffer") == 'swap')
    check('shape: no page errors', not errs, errs[:2]); ctx.close()
    # restore on a fresh phone, then an old backup over it
    ctx, pg, errs = fresh(b); finish(pg)
    check('a default setup stores none of the new keys', all(key(pg, k) is None for k in NEW))
    pg.evaluate("d=>applyBackupData(d)", data); pg.wait_for_timeout(600)
    check('restore brings back the plan, flag, goal id and answer', pg.evaluate("activeSplitId") == 'full-body-easy' and all(key(pg, k) == v for k, v in zip(NEW, ['1', 'shape', 'swap'])))
    oldb = json.load(open(os.path.join(HERE, '..', 'fixtures', 'block-complete-backup.json')))
    pg.evaluate("d=>applyBackupData(d)", oldb); pg.wait_for_timeout(600)
    check('an old backup restores with the flag off', pg.evaluate("Object.keys(sessions).length") > 0 and not pg.evaluate("beginnerStart") and pg.evaluate("goalId") is None and all(key(pg, k) is None for k in NEW))
    check('restore: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- Not yet ----------
    ctx, pg, errs = fresh(b)
    pg.click('#onbFlowExpNo'); pg.wait_for_timeout(150)
    check('Not yet: Start easy offered, the pick stays 4 days', days(pg) == ['Start easy, 3 days', '3 days', '4 days on', '5 days', '6 days'], days(pg))
    pg.click('#onbFlowExpYes'); pg.wait_for_timeout(150)
    check('Yes: Start easy no longer offered', days(pg) == ['3 days', '4 days on', '5 days', '6 days'], days(pg))
    pg.click('#onbFlowExpNo'); pg.wait_for_timeout(150)
    finish(pg)
    check('Not yet on 4 days: Upper / Lower, flag on, no goal id', pg.evaluate("activeSplitId") == 'upper-lower' and key(pg, 'monk_beginner_start_v1') == '1' and key(pg, 'monk_goal_id_v1') is None)
    check('Not yet: no barbell card off Start easy', pg.evaluate("setTrainWeek(5),barbellOfferHTML()") == '' and pg.evaluate("easyCue(EX_BY_ID['flat-bb-bench'])") == '')
    pg.evaluate("setTrainWeek(0);document.querySelectorAll('#aboutIntro,.settings-modal-overlay').forEach(m=>m.style.display='none');openChangePlanModal()"); pg.wait_for_timeout(300)
    cp = pg.evaluate("[...document.querySelectorAll('#cpDaysOptions .plan-days-n')].map(b=>b.textContent)")
    check('Change plan offers Start easy with the flag on', cp[0] == 'Start easy, 3 days', cp)
    pg.evaluate("changePlanPickDays('easy')"); pg.wait_for_timeout(200)
    check('Change plan: Start easy asks first', 'switch you to Start easy, 3 days' in pg.inner_text('#cpStep2Text'))
    pg.click('#cpStep2Options button:has-text("Continue")'); pg.wait_for_timeout(500)
    check('Change plan: now on Start easy', pg.evaluate("activeSplitId") == 'full-body-easy' and lists(pg) == FULL, lists(pg))
    pg.evaluate("setTrainWeek(4);document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none');goTab('training');renderPlanActive()"); pg.wait_for_timeout(400)
    pg.click('#bbOffer button:has-text("Not yet")'); pg.wait_for_timeout(300)
    check('Not yet on the card: nothing swapped, the card is gone for good', pg.evaluate("activeVariant(EX_BY_ID['goblet-squat-b'])") == 'Deep Goblet Squat' and key(pg, 'monk_barbell_offer_v1') == 'no' and pg.evaluate("!document.getElementById('bbOffer')"))
    pg.reload(); pg.wait_for_timeout(1500)
    check('Not yet on the card: still gone after a reload', pg.evaluate("setTrainWeek(4),barbellOfferHTML()") == '')
    check('Not yet: no page errors', not errs, errs[:2]); ctx.close()
    # Not yet with Start easy picked in onboarding
    ctx, pg, errs = fresh(b)
    pg.click('#onbFlowExpNo'); pg.wait_for_timeout(150); pg.click('#onbFlowLiftDaysPills button:has-text("Start easy")'); finish(pg)
    check('Not yet, Start easy picked: on Start easy with the flag', pg.evaluate("activeSplitId") == 'full-body-easy' and key(pg, 'monk_beginner_start_v1') == '1')
    ctx.close()
    # Leaving Get back in shape
    ctx, pg, errs = fresh(b)
    goal(pg, 'Get back in shape'); goal(pg, 'Build muscle')
    check('another goal after Get back in shape: 3 days, no Start easy', days(pg) == ['3 days on', '4 days', '5 days', '6 days'], days(pg))
    finish(pg)
    check('that setup stores no new keys and the plain Full Body', all(key(pg, k) is None for k in NEW) and pg.evaluate("activeSplitId") == 'full-body')
    ctx.close()
    # ---------- the four equipment choices ----------
    # Test edit (8.93 start-easy-polish, asked for): Home gym and Dumbbells only get Incline Dumbbell Press on B
    # and Glute Bridge for the leg curl; Bodyweight and bands gets Glute Bridge for Banded Leg Curl.
    WANT = {
        'Full gym': FULL,
        'Home gym with a barbell and rack': [['Deep Goblet Squat', 'Dumbbell Bench Press', 'Incline Dumbbell Row', 'Dumbbell Rear Delt Raise', 'Plank'],
            ['Dumbbell RDL', 'Incline Dumbbell Press', 'Band Lat Pulldown', 'Dumbbell Lateral Raise', 'Dumbbell Curl'],
            ['Dumbbell Step Up', 'Dumbbell Seated Shoulder Press', 'Single Arm Dumbbell Row', 'Glute Bridge', 'Overhead Dumbbell Extension']],
        'Dumbbells only': [['Deep Goblet Squat', 'Dumbbell Bench Press', 'Incline Dumbbell Row', 'Dumbbell Rear Delt Raise', 'Plank'],
            ['Dumbbell RDL', 'Incline Dumbbell Press', 'Dumbbell Pullover', 'Dumbbell Lateral Raise', 'Dumbbell Curl'],
            ['Dumbbell Step Up', 'Dumbbell Seated Shoulder Press', 'Single Arm Dumbbell Row', 'Glute Bridge', 'Overhead Dumbbell Extension']],
        'Bodyweight and bands': [['Band Squat', 'Incline Push Up', 'Inverted Row', 'Band Pull Aparts', 'Plank'],
            ['Band Stiff Leg Deadlift', 'Incline Push Up', 'Band Lat Pulldown', 'Band Lateral Raise', 'Band Curl'],
            ['Band Squat', 'Band Shoulder Press', 'Inverted Row', 'Glute Bridge', 'Band Overhead Tricep Extension']]}
    for eq, want in WANT.items():
        ctx, pg, errs = fresh(b)
        goal(pg, 'Get back in shape'); pg.click('#onbFlowEquipPills button:has-text("%s")' % eq); pg.wait_for_timeout(150)
        finish(pg)
        check(eq + ': Start easy', pg.evaluate("activeSplitId") == 'full-body-easy')
        check(eq + ': day lists', lists(pg) == want, lists(pg))
        flat = [x for w in pg.evaluate(PLAN) for d in w for x in d]
        check(eq + ': every lift fits the equipment, 2 sets, 8 reps or more, no barbell', all(x[4] and x[1] == 2 and x[2] >= 8 and x[5] != 'barbell' and 'empty bar' not in x[3] for x in flat), [x for x in flat if not (x[4] and x[1] == 2 and x[2] >= 8 and x[5] != 'barbell')][:3])
        check(eq + ': nothing kept for missing gear', pg.evaluate("equipKept.length") == 0)
        card = pg.evaluate("setTrainWeek(4),barbellOfferHTML()") != ''
        check(eq + ': barbell card only with a barbell', card == (eq in ('Full gym', 'Home gym with a barbell and rack')))
        safe = 'Before a barbell bench, set the safety bars in your rack.' in pg.evaluate("barbellOfferHTML()")
        check(eq + ': safety bars line only for the home gym', safe == (eq == 'Home gym with a barbell and rack'))
        presses = [n for d in lists(pg) for n in d if re.search(r'Bench Press|Chest Press|Dumbbell Press|Push Up', n)]
        if eq != 'Bodyweight and bands':  # no other hand written beginner press without gear; written down in the report
            check(eq + ': no press on two days', len(presses) == len(set(presses)), presses)
        pg.evaluate("document.querySelectorAll('#aboutIntro,.settings-modal-overlay').forEach(m=>m.style.display='none')")
        go(pg, 'training'); pg.evaluate("setTrainWeek(0);switchDay('fbe-a');renderPlanActive();paPickEx('chest-supp-row')"); pg.wait_for_timeout(300)
        note = 'Needs a sturdy bar or a sturdy table.' in pg.inner_text('#planActive')
        check(eq + ': sturdy bar note only where Inverted Row is on the card', note == (eq == 'Bodyweight and bands'))
        gb = pg.evaluate("(l=>[l.id,l.cues||[],l.mistake||''])(EX_BY_NAME[normName('Glute Bridge')])")
        check(eq + ': Glute Bridge has its own id, cues and a common mistake', gb[0] == 'bw-glute-bridge' and len(gb[1]) >= 2 and gb[2], gb)
        check(eq + ': no page errors', not errs, errs[:2]); ctx.close()
    # ---------- 8.93: someone who picked Start easy in 8.91 keeps the plan they have ----------
    ctx, pg, errs = fresh(b)
    goal(pg, 'Get back in shape'); pg.click('#onbFlowEquipPills button:has-text("Dumbbells only")'); pg.wait_for_timeout(150)
    finish(pg)
    # what 8.91 stored for Dumbbells only: Dumbbell Bench Press on B and Lying Dumbbell Leg Curl on C
    pg.evaluate("variantChoice['machine-chest-press']='Dumbbell Bench Press';variantChoice['leg-curl']='Lying Dumbbell Leg Curl';persistVariants()")
    pg.reload(); pg.wait_for_timeout(1500)
    OLD = [['Deep Goblet Squat', 'Dumbbell Bench Press', 'Incline Dumbbell Row', 'Dumbbell Rear Delt Raise', 'Plank'],
           ['Dumbbell RDL', 'Dumbbell Bench Press', 'Dumbbell Pullover', 'Dumbbell Lateral Raise', 'Dumbbell Curl'],
           ['Dumbbell Step Up', 'Dumbbell Seated Shoulder Press', 'Single Arm Dumbbell Row', 'Lying Dumbbell Leg Curl', 'Overhead Dumbbell Extension']]
    check('8.91 Start easy profile: day lists unchanged', lists(pg) == OLD, lists(pg))
    s0 = [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in SKIP]
    pg.evaluate("document.querySelectorAll('#aboutIntro,.settings-modal-overlay').forEach(m=>m.style.display='none')")
    for t in ['today', 'training', 'running', 'info', 'today']: go(pg, t)
    pg.reload(); pg.wait_for_timeout(1500)
    check('8.91 Start easy profile: storage byte for byte identical', [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in SKIP] == s0)
    check('8.91 Start easy profile: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- an existing profile ----------
    ctx, pg, errs = page(b, 390, 844)
    d0 = [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in SKIP[:2]]
    for t in ['today', 'training', 'running', 'info']: go(pg, t)
    pg.evaluate("openChangePlanModal()"); pg.wait_for_timeout(300)
    cp = pg.evaluate("[...document.querySelectorAll('#cpDaysOptions .plan-days-n')].map(b=>b.textContent)")
    check('existing profile: Change plan offers no Start easy', cp == ['3 days', '4 days', '5 days', '6 days'], cp)
    pg.evaluate("closeChangePlanModal && closeChangePlanModal()") if pg.evaluate("typeof closeChangePlanModal==='function'") else None
    check('existing profile: no barbell card, no form cue', pg.evaluate("barbellOfferHTML()") == '' and pg.evaluate("easyCue(EX_BY_ID['flat-bb-bench'])") == '')
    sp = json.loads(pg.evaluate("JSON.stringify(buildBackupData().sessionPrefs)"))
    check('existing profile: the backup has none of the new fields', not any(k in sp for k in ('beg', 'gid', 'bbo')), sp)
    pg.reload(); pg.wait_for_timeout(1500)
    check('existing profile: storage byte for byte identical', [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in SKIP[:2]] == d0)
    # an existing user who once answered Not yet: still nothing
    pg.evaluate("localStorage.setItem('monk_lift_experience_v1','no')"); pg.reload(); pg.wait_for_timeout(1500)
    d1 = pg.evaluate(DUMP)
    pg.evaluate("openChangePlanModal()"); pg.wait_for_timeout(300)
    cp = pg.evaluate("[...document.querySelectorAll('#cpDaysOptions .plan-days-n')].map(b=>b.textContent)")
    check('stored Not yet alone: no Start easy, no flag', cp == ['3 days', '4 days', '5 days', '6 days'] and not pg.evaluate("beginnerStart"), cp)
    pg.reload(); pg.wait_for_timeout(1500)
    check('stored Not yet alone: storage unchanged', pg.evaluate(DUMP) == d1)
    check('existing profile: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
