"""8.56: the exercise library, about 400 lifts. As a user at 390.
Swap lists per muscle group have at least 20 options, with lifts you use first. A library lift added from the
sheet is logged, survives a reload. No duplicate names, every lift has a cue, no dash or "!" in new text.
The 143 ids and names from before are unchanged. The equipment filter keeps lifts you cannot do out of the top picks."""
import sys, os, json, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
OLD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ids_143.json')))
GROUPS = {'Chest': 'flat-bb-bench', 'Back': 'lat-pulldown', 'Shoulders': 'seated-ohp', 'Arms': 'ez-bar-curl', 'Legs': 'bb-squat', 'Core': 'ab-wheel'}
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, w=390, h=844)
    ex = pg.evaluate("EXERCISES.map(e=>({id:e.id,name:e.name,day:e.day,muscle:e.muscle,cue:EX_CUES[e.id]||'',equip:e.equip||[]}))")
    check('about 400 lifts in the library', 380 <= len(ex) <= 500, len(ex))
    have = {e['id']: e['name'] for e in ex}
    #  8.60: names lost their dashes (Single-Arm Cable Row is Single Arm Cable Row); ids never change.
    check('the 143 ids from before are all there with the same names', all(have.get(i) == n.replace('-', ' ') for i, n in OLD), [x for x in OLD if have.get(x[0]) != x[1].replace('-', ' ')][:3])
    check('the first 143 keep their order', [e['id'] for e in ex[:143]] == [i for i, n in OLD])
    norm = lambda n: re.sub(r's$', '', re.sub(r'[^a-z0-9]', '', n.lower()))
    names = [norm(e['name']) for e in ex]
    check('no duplicate names', len(names) == len(set(names)), [n for n in names if names.count(n) > 1][:4])
    check('no duplicate ids', len({e['id'] for e in ex}) == len(ex))
    new = [e for e in ex if e['day'] == 'mx']
    form = pg.evaluate("EXERCISES.filter(e=>e.day==='mx').map(e=>[e.name,e.cues||[],e.mistake||''])")
    check('every new lift has a cue, two or three short cues and one common mistake', all(e['cue'] for e in new) and all(2 <= len(c) <= 3 and all(0 < len(x) <= 90 for x in c) and m for n, c, m in form), [f[0] for f in form if not (2 <= len(f[1]) <= 3 and f[2])][:3])
    check('no dash or "!" in new cues or mistakes', not [f for f in form if re.search(r'[-\u2013\u2014!]', ' '.join(f[1]) + f[2])])
    check('no dash or "!" in new names or cues', not [e for e in new if re.search(r'[-–—!]', e['name'] + e['cue'])])
    check('new lifts use known muscles and equipment', pg.evaluate("(l)=>l.every(e=>MUSCLE_LABEL[e.muscle]&&e.equip.every(q=>EQUIP_LABEL[q]))", new))
    # ---- Swap lists per group, usual lifts first.
    for g, eid in GROUPS.items():
        o = pg.evaluate("(id)=>{const o=swapOptions(EX_BY_ID[id]);return o.curated.length+o.more.length}", eid)
        check('%s: the swap list has at least 20 options' % g, o >= 20, o)
    go(pg, 'quicklog'); pg.click('#qlOldBtn'); pg.click('#quicklogPicker button'); pg.wait_for_timeout(200)
    pg.fill('#exSheetQ', 'zottman'); pg.wait_for_timeout(200)
    t = pg.inner_text('#exSheetList')
    check('the add sheet finds a library lift by typing', 'Dumbbell Zottman Curl' in t, t[:100])
    pg.click('#exSheetList .ex-row[data-id="mx-dumbbell-zottman-curl"]'); pg.wait_for_timeout(250)
    check('it opens in Quick Log', pg.inner_text('#quicklogFormTitle') == 'Dumbbell Zottman Curl')
    pg.fill('#qlWeight', '25'); pg.fill('#qlReps', '10'); pg.click('#qlSaveBtn'); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(1500)
    s = pg.evaluate("(sessions['mx-dumbbell-zottman-curl']||[]).map(e=>[e.weight,e.reps])")
    check('after a reload the set is still there', s == [[25, 10]], s)
    o = pg.evaluate("(()=>{const o=swapOptions(EX_BY_ID['ez-bar-curl']);return [o.curated, o.more]})()")
    check('in the curl swap list it moves up with your usual lifts', 'Dumbbell Zottman Curl' in o[0] and 'Dumbbell Zottman Curl' not in o[1], o[0])
    rest = [n for n in o[1]]
    check('library extras follow, not ahead of your usual lifts', len(rest) >= 10, len(rest))
    # ---- Equipment filter.
    pg.evaluate("equipOwned=['dumbbell','bodyweight']")
    top = pg.evaluate("(()=>{const out={};['flat-bb-bench','lat-pulldown','bb-squat','ez-bar-curl','seated-ohp'].forEach(id=>{out[id]=swapTop(EX_BY_ID[id]).map(n=>nameEquip(n))});return out})()")
    check('with only dumbbells and body weight, top picks use only those', all(q in ('dumbbell', 'bodyweight') for l in top.values() for q in l), top)
    pg.evaluate("equipOwned=['machine','cable']")
    top = pg.evaluate("swapTop(EX_BY_ID['bb-squat']).map(n=>nameEquip(n))")
    check('with only machines and cables, the squat top picks use those', top and all(q in ('machine', 'cable') for q in top), top)
    pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(200)
    check('Settings shows the credit line', pg.inner_text('#settingsCredit') == 'Exercise names and categories from maxwu/exercises-dataset (MIT) and free-exercise-db.')
    check('no page errors', not errs, errs[:2])
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
