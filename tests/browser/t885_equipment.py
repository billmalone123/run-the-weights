"""8.85 equipment question. A fresh profile for each of the four choices: onboarding asks it, the plan swaps each lift
that needs missing equipment for the best same muscle swap, a lift with none stays with a short note, swap lists and
search put lifts you can do first, search still finds everything, and Settings shows and changes the choice without
touching the plan. Unanswered means Full gym. An existing profile stays byte for byte identical and shows Full gym. A
backup from before 8.84 still restores, and a new backup carries the choice and the kept list."""
import sys, os, json, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
LABELS = {'full': 'Full gym', 'home': 'Home gym with a barbell and rack', 'dumbbell': 'Dumbbells only', 'bodyweight': 'Bodyweight and bands'}
PLAN = "splitDayIds().flatMap(d=>programmedDayExercises(d)).filter(e=>e&&!e.custom)"
DUMP = "JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]))"
#  Opening tabs writes the last tab and day, as on 8.83; every other key must match byte for byte.
NAV = ('monk_mode_last_tab_v1', 'monk_mode_last_day_v1')
def stored(pg): return [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in NAV]
def onboard(pg, choice):
    pg.evaluate("showOnbFlow();onbFlowShowScreen(2)"); pg.wait_for_timeout(200)
    q = pg.inner_text('#onbFlowScreen2')
    check(choice + ': onboarding asks What equipment do you have?', 'What equipment do you have?' in q)
    check(choice + ': four plain choices', pg.evaluate("[...document.querySelectorAll('#onbFlowEquipPills button')].map(b=>b.textContent)") == list(LABELS.values()))
    if choice != 'none':
        pg.click('#onbFlowEquipPills button:has-text("%s")' % LABELS[choice])
    pg.evaluate("onbFlowNext2()"); pg.wait_for_timeout(300)
with sync_playwright() as p:
    b = p.chromium.launch()
    for choice in ['none', 'full', 'home', 'dumbbell', 'bodyweight']:
        ctx, pg, errs = page(b, 390, 844, seed=False)
        before = pg.evaluate("JSON.stringify(variantChoice)")
        onboard(pg, choice)
        want = 'full' if choice == 'none' else choice
        check(choice + ': the setting reads ' + want, pg.evaluate("equipPresetId()") == want)
        r = pg.evaluate("""()=>{const out={swapped:[],kept:[],bad:[]};%s.forEach(e=>{const n=activeVariant(e);
            if(n!==e.name)out.swapped.push([e.name,n,EX_BY_NAME[normName(n)]?EX_BY_NAME[normName(n)].muscle:e.muscle,e.muscle]);
            if(!canDoName(n)){if(equipKept.includes(e.id))out.kept.push(e.id);else out.bad.push(n)}});return out}""" % PLAN)
        if want == 'full':
            check(choice + ': nothing swapped, nothing kept, no new key', pg.evaluate("JSON.stringify(variantChoice)") == before and not r['swapped'] and not r['kept']
                  and pg.evaluate("localStorage.getItem('monk_equip_kept_v1')") is None, r)
        else:
            check(choice + ': every plan lift is one you can do or kept with a note', not r['bad'], r['bad'][:5])
            check(choice + ': some lifts were swapped', len(r['swapped']) > 0, r)
            check(choice + ': every swap trains the same muscle', all(s[2] == s[3] for s in r['swapped']), [s for s in r['swapped'] if s[2] != s[3]][:3])
            print('   %s: %d swapped, %d kept' % (choice, len(r['swapped']), len(r['kept'])))
            # A kept lift shows the short note on its card.
            if r['kept']:
                note = pg.evaluate("id=>equipKeptNote(EX_BY_ID[id])", r['kept'][0])
                check(choice + ': a kept lift has a short note', 'No swap fits your equipment, so it stays.' in note, note)
            # Swap lists: lifts you can do come first. Search still finds everything.
            ex = pg.evaluate("%s.find(e=>e.muscle==='quads').id" % PLAN)
            o = pg.evaluate("id=>{const o=swapOptions(EX_BY_ID[id]);return o.curated.map(n=>canDoName(n))}", ex)
            check(choice + ': the swap list puts lifts you can do first', o == sorted(o, key=lambda x: not x), o)
            res = pg.evaluate("liftSearch('squat')")
            cd = pg.evaluate("l=>l.map(n=>canDoName(n))", res)
            check(choice + ': search still finds Barbell Squat', 'Barbell Squat' in res, res[:6])
            check(choice + ': search puts a lift you can do above Barbell Squat', want == 'home' or res.index('Barbell Squat') > cd.index(True), res[:6])
            check(choice + ': an exact name still comes first', pg.evaluate("liftSearch('Barbell Squat')[0]") == 'Barbell Squat')
            # A backup carries the choice and the kept list, and restores it.
            data = pg.evaluate("JSON.stringify(buildBackupData())")
            sp = json.loads(data)['sessionPrefs']
            check(choice + ': the backup carries the equipment, the kept list and the answer', sp['equip'] == pg.evaluate("equipOwned") and sp['kept'] == r['kept'] and sp['asked'] is True, sp)
        # Settings shows the choice; changing it never swaps a plan lift.
        pg.evaluate("onbFlowFinish();document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none');openSettingsModal()"); pg.wait_for_timeout(300)
        # The row shows only for someone who answered in onboarding, so people never asked see Settings as before (t884).
        check(choice + ': Settings shows the row only after an answer', pg.is_visible('#equipPresetGroup') == (choice != 'none'))
        if choice == 'none':
            check('none: nothing stored for an unanswered question', pg.evaluate("localStorage.getItem('monk_equip_asked_v1')") is None)
            pg.evaluate("setAdvanced(true)"); pg.wait_for_timeout(200)
            check('none: still hidden in the advanced view', not pg.is_visible('#equipPresetGroup'))
            pg.evaluate("equipAsked=true;renderSessionPrefs()"); pg.wait_for_timeout(200)
        on = pg.evaluate("[...document.querySelectorAll('#equipPresetGroup button.on')].map(b=>b.textContent)")
        check(choice + ': Settings shows ' + LABELS[want], on == [LABELS[want]], on)
        vc = pg.evaluate("JSON.stringify(variantChoice)")
        pg.click('#equipPresetGroup button:has-text("Bodyweight and bands")'); pg.wait_for_timeout(200)
        check(choice + ': changing it in Settings swaps no plan lift', pg.evaluate("JSON.stringify(variantChoice)") == vc and pg.evaluate("equipPresetId()") == 'bodyweight')
        pg.reload(); pg.wait_for_timeout(1300)
        check(choice + ': the Settings choice survives a reload', pg.evaluate("equipPresetId()") == 'bodyweight')
        txt = pg.inner_text('#onbFlowScreen2') + pg.evaluate("document.getElementById('equipPresetGroup').parentNode.innerText")
        check(choice + ': no dash or exclamation mark in the new text', not re.search(r'[!–—]| - ', txt))
        check(choice + ': no page errors', not errs, errs[:2])
        ctx.close()
    # An existing profile: no change at all.
    ctx, pg, errs = page(b, 390, 844)
    d0 = stored(pg)
    for t in ['today', 'training', 'running', 'calendar']: go(pg, t)
    pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(300); pg.evaluate("closeSettingsModal()")
    pg.reload(); pg.wait_for_timeout(1500)
    check('existing: storage stays byte for byte identical', stored(pg) == d0)
    check('existing: reads as Full gym, no kept list, never asked', pg.evaluate("equipPresetId()") == 'full' and pg.evaluate("equipKept.length") == 0 and pg.evaluate("equipAsked") is False)
    check('existing: no equipment note on any card', 'No swap fits your equipment' not in pg.evaluate("document.body.innerText"))
    # A backup from before 8.84 (no kept list) still restores.
    old = json.load(open(os.path.join(HERE, '..', 'fixtures', 'block-complete-backup.json')))
    check('the old backup has no kept list', 'kept' not in json.dumps(old.get('sessionPrefs') or {}))
    pg.evaluate("d=>applyBackupData(d)", old); pg.wait_for_timeout(500)
    check('an old backup restores: sessions back, Full gym, no kept list', pg.evaluate("Object.keys(sessions).length") > 0 and pg.evaluate("equipKept.length") == 0
          and pg.evaluate("localStorage.getItem('monk_equip_kept_v1')") is None)
    check('existing: no page errors', not errs, errs[:2])
    ctx.close()
    # No swap fits: with only a jump rope, plan lifts stay as they are, each with the short note on its card.
    ctx, pg, errs = page(b, 390, 844, seed=False)
    r = pg.evaluate("equipOwned=['rope'];const v=JSON.stringify(variantChoice);fitPlanToEquipment();renderDaySections();[equipKept.length,JSON.stringify(variantChoice)===v||Object.keys(variantChoice).length>0]")
    check('no swap fits: lifts are kept and listed', r[0] > 0, r)
    go(pg, 'training'); pg.evaluate(PA_OFF); pg.wait_for_timeout(300)
    check('no swap fits: the card shows the short note', 'No swap fits your equipment, so it stays.' in pg.evaluate("document.body.innerText"))
    check('no swap fits: no page errors', not errs, errs[:2])
    ctx.close()
    b.close()
sys.exit(1 if done() else 0)
