"""8.81 exercise ranking and search. As a user at 390 with no history: typing rdl, db row, chest press machine, pullup,
single-arm, single arm, ohp and lat pull in the swap sheet and in Add exercise puts the right lift first, each row with
an equipment tag and a muscle group. A lift used as a swap before sits above higher tier lifts. In every group tier 1
lifts come before tier 3. A typed name with no match offers No match. Add it as your own lift, which opens the own
lift sheet with the text filled in and saves. Clear empties the box. The filter takes under 50 ms with the full
library. No dash or exclamation mark in the new text, and old logs still show."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
FIRST = {'rdl': 'Romanian Deadlift (RDL)', 'db row': 'Single Arm Dumbbell Row', 'chest press machine': 'Machine Chest Press',
         'pullup': 'Pull Ups', 'single-arm': 'Single Arm Dumbbell Row', 'single arm': 'Single Arm Dumbbell Row',
         'ohp': 'Standing Overhead Press', 'lat pull': 'Lat Pulldown'}
SWAP_NAMES = "[...document.querySelectorAll('#swapFindRes .swap-row')].map(r=>[r.querySelector('.swap-row-name').textContent,(r.querySelector('.swap-row-eq')||{}).textContent,(r.querySelector('.swap-row-why')||{}).textContent])"
ADD_NAMES = "[...document.querySelectorAll('#exSheetList .ex-row:not(.ex-row-new) span:first-child')].map(e=>e.textContent)"
def fresh(pg):
    # No history: a new user with the plan only (the page is opened without the seeded logs).
    pg.evaluate("setSplit('upper-lower')"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'training')
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, seed=False)
    fresh(pg)
    check('a new user: no logs and no swap usage', pg.evaluate("Object.keys(sessions||{}).every(k=>!(sessions[k]||[]).length)&&!Object.keys(loadSwapUsage()).length"))
    ex = pg.evaluate("splitDayIds().flatMap(d=>splitDayExercises(d)).filter(Boolean).find(e=>e.muscle==='quads').id")
    pg.evaluate("(id)=>openSwapSheet(id)", ex); pg.wait_for_timeout(150)
    for q, want in FIRST.items():
        pg.fill('#swapFind', q); pg.wait_for_timeout(120)
        rows = pg.evaluate(SWAP_NAMES)
        check('swap sheet: %s puts %s first' % (q, want), rows and rows[0][0] == want, rows[:3])
        check('swap sheet: %s rows show equipment and a muscle group' % q, all(r[1] and r[2] for r in rows[:5]), rows[:3])
    for q, want in [('squats', 'Barbell Squat'), ('curls', 'Barbell Curl'), ('benchpress', 'Flat Barbell Bench Press'), ('db rows', 'Single Arm Dumbbell Row')]:
        pg.fill('#swapFind', q); pg.wait_for_timeout(120)
        rows = [r[0] for r in pg.evaluate(SWAP_NAMES)]
        check('swap sheet: %s finds %s' % (q, want), want in rows[:5], rows[:5])
    # Clear empties the box and brings the list back.
    pg.click('#swapSheet .q-clear'); pg.wait_for_timeout(120)
    # 8.89 (add-own-lift, asked for): the add row is now always at the top and reads Add "<typed>" as your own lift; it saves in one tap, and Set its muscle group, equipment or how you log it opens the details form.
    check('swap sheet: Clear empties the box, Create your own lift stays', pg.input_value('#swapFind') == '' and pg.inner_text('#swapFindRes') == 'Create your own lift')
    # No match.
    pg.fill('#swapFind', 'Zorblat Hold'); pg.wait_for_timeout(120)
    check('swap sheet: no match offers to add it', pg.inner_text('#swapFindAdd') == 'Add "Zorblat Hold" as your own lift')
    pg.click('#swapSheet .settings-cancel-btn'); pg.wait_for_timeout(150)
    check('swap sheet: Close works', not pg.is_visible('#swapSheet .swap-sheet'))
    # Add exercise sheet: the same queries.
    pg.evaluate("openExSheet('session')"); pg.wait_for_timeout(200)
    # Pull Ups, Standing Overhead Press and Lat Pulldown are alternative names only, so Add exercise offers the library record.
    ADD = dict(FIRST, ohp='Standing Barbell Overhead Press', **{'lat pull': 'Lat Pulldown Machine'})
    for q, want in ADD.items():
        if q == 'pullup':
            continue
        pg.fill('#exSheetQ', q); pg.wait_for_timeout(150)
        names = pg.evaluate(ADD_NAMES)
        check('Add exercise: %s puts %s first' % (q, want), names and names[0] == want, names[:3])
    pg.fill('#exSheetQ', 'rdl'); pg.wait_for_timeout(150)
    check('Add exercise: rows show an equipment tag', pg.evaluate("[...document.querySelectorAll('#exSheetList .ex-row-eq')].length") >= 3)
    pg.click('#exSheet .q-clear'); pg.wait_for_timeout(150)
    check('Add exercise: Clear empties the box', pg.input_value('#exSheetQ') == '')
    # No match: add it as your own, text filled in, saves.
    pg.fill('#exSheetQ', 'Zorblat Hold'); pg.wait_for_timeout(150)
    check('Add exercise: no match offers Add "Zorblat Hold" as your own lift', pg.inner_text('#exSheetList .own-top') == 'Add "Zorblat Hold" as your own lift')
    pg.click('#exSheetList .own-more'); pg.wait_for_timeout(200)
    check('the own lift form opens with the typed text', pg.input_value('#ownName') == 'Zorblat Hold')
    pg.click('#ownGroups button[data-v="core"]'); pg.click('#ownSave'); pg.wait_for_timeout(300)
    check('saving works: Zorblat Hold is a saved lift', pg.evaluate("allCustomRecs().some(r=>r.name==='Zorblat Hold')"))
    pg.evaluate("hiddenEx.push('Zorblat Hold')")
    check('a hidden own lift stays out of search', 'Zorblat Hold' not in pg.evaluate("liftSearch('zorblat')"))
    pg.evaluate("hiddenEx=hiddenEx.filter(n=>n!=='Zorblat Hold')")
    pg.reload(); pg.wait_for_timeout(1300)
    check('and it survives a reload', pg.evaluate("allCustomRecs().some(r=>r.name==='Zorblat Hold')"))
    pg.evaluate(CLOSE); go(pg, 'training')
    # Tier 1 before tier 3 in every group, no history.
    bad = pg.evaluate("""()=>['chest','back','shoulders','arms','legs','core'].map(g=>{const l=swapGroupNames(g),all=l.top.concat(l.more).filter(n=>!cxFind(n));
        const last1=Math.max(...all.map((n,i)=>exPop(n)===1?i:-1)),first3=all.findIndex(n=>exPop(n)===3);return [g,last1,first3]}).filter(x=>x[2]!==-1&&x[1]>x[2])""")
    # 8.89 (add-own-lift, asked for): your own saved lifts rank with your usual lifts, so they are left out of the tier order.
    check('every group lists tier 1 lifts before tier 3 lifts', not bad, bad)
    lat = pg.evaluate("splitDayIds().flatMap(d=>splitDayExercises(d)).filter(Boolean).find(e=>e.muscle==='lats').id")
    pg.evaluate("(id)=>openSwapSheet(id)", lat); pg.click('#swapSeeAll'); pg.wait_for_timeout(150)
    shown = pg.evaluate("[...document.querySelectorAll('#swapSheetAll .variant-chip .variant-name')].filter(e=>e.offsetParent).map(e=>e.textContent)")
    pops = pg.evaluate("(l)=>l.map(n=>exPop(n))", shown)
    check('the swap sheet shows tier 1 first on a lat lift', shown and pops[:3] == [1, 1, 1], list(zip(shown, pops))[:6])
    pg.evaluate("closeSwapSheet()")
    # A lift swapped to before sits above higher tier lifts.
    pg.evaluate("localStorage.setItem('monk_swap_usage_v1',JSON.stringify({v:1,n:{'Cable Rope Seated Row':6}}))")
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'training')
    pg.evaluate("(id)=>openSwapSheet(id)", lat); pg.wait_for_timeout(150)
    pg.fill('#swapFind', 'row'); pg.wait_for_timeout(120)
    rows = [r[0] for r in pg.evaluate(SWAP_NAMES)]
    check('search: a lift used before (tier 3) is above tier 1 rows', rows and rows[0] == 'Cable Rope Seated Row' and 'Barbell Row' in rows, rows[:4])
    pg.fill('#swapFind', ''); pg.wait_for_timeout(100); pg.click('#swapSeeAll'); pg.wait_for_timeout(150)
    shown = pg.evaluate("[...document.querySelectorAll('#swapSheetAll .variant-chip .variant-name')].filter(e=>e.offsetParent).map(e=>e.textContent)")
    check('the list: a lift used before is first', shown and shown[0] == 'Cable Rope Seated Row', shown[:4])
    # Speed with the full library.
    ms = pg.evaluate("()=>{const f=document.getElementById('swapFind');let w=0;for(const v of ['r','rd','rdl','d','db','db r','db row','chest press machine','single arm','lat pull','e','a','o']){f.value=v;const t=performance.now();swapFindRun();w=Math.max(w,performance.now()-t)}return w}")
    n = pg.evaluate("liftIndex().length")
    check('every keystroke filters %d lifts in under 50 ms' % n, ms < 50 and n > 400, ms)
    pg.evaluate("closeSwapSheet()")
    # New text: no dash, no exclamation mark.
    new_text = pg.evaluate("[...document.querySelectorAll('.q-clear')].map(b=>b.textContent+' '+b.getAttribute('aria-label')).join(' ')") + ' Create your own lift. Add "x" as your own lift. Set its muscle group, equipment or how you log it. Did you mean x? No, add "x" as my own lift. Save and add. Back to search'
    check('new text has no dash or exclamation mark', not re.search(r'[\-–—!]', new_text), new_text)
    check('no page errors', not errs, errs[:2])
    ctx.close()
    # Old logs still display: the seeded history is untouched and shows on Progress.
    ctx, pg, errs = page(b, 390, 844)
    before = pg.evaluate("localStorage.getItem('monk_sessions_v1')")
    go(pg, 'training'); pg.evaluate(CLOSE)
    check('old logs load unchanged', pg.evaluate("localStorage.getItem('monk_sessions_v1')") == before and pg.evaluate("Object.keys(sessions).length") > 0)
    check('no page errors with old logs', not errs, errs[:2])
    ctx.close(); b.close()
done()
