"""8.58: bodyweight and timed logging, as a user at 390 on the Lift card.
Pull ups with no weight, reload. A barbell lift switched to Bodyweight, BW, reload, switched back: the old weighted
set is untouched. Added weight, assisted, a timed plank. DONE, Reopen, another bodyweight set. Swap weighted to
bodyweight and back. A custom Bodyweight exercise, reload. Old localStorage shows its sets exactly as before.
No NaN, undefined or dash text on these screens."""
import sys, os, json, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
def reopen(pg):
    pg.reload(); pg.wait_for_timeout(1500); pg.evaluate(CLOSE)
def card(pg): return pg.evaluate("(document.querySelector('#planActive .pa-card')||{}).innerText||''")
#  A finished lift opens on its last set for a change, so that set is read from the frame it shows in.
def done_rows(pg): return pg.evaluate("(()=>{const r=[...document.querySelectorAll('#planActive .pa-set.done .r')].map(x=>x.textContent);const ex=EX_BY_ID[PA.ex],lg=ex&&PA.slot&&paLoggedSet(ex,PA.slot);if(lg&&document.querySelector('#planActive .pa-frame'))r.push(paSetTxt(lg,ex));return r})()")
def lt_on(pg): return pg.evaluate("(document.querySelector('#planActive .pa-ltb.on')||{}).textContent||''")
def bad_text(t): return re.findall(r'.{0,20}(?:NaN|undefined|Infinity| — | – ).{0,20}', t)
DAY = {'lat-pulldown': 'upper-a', 'ab-wheel': 'lower-a'}
def on_day(pg, ex_id):
    go(pg, 'training'); pg.evaluate("(d)=>switchDay(d)", DAY.get(ex_id, 'upper-a')); pg.wait_for_timeout(200)
def pick(pg, ex_id):
    on_day(pg, ex_id); pg.evaluate("(id)=>paPickEx(id)", ex_id); pg.wait_for_timeout(250)
def swap_to(pg, ex_id, name):
    on_day(pg, ex_id); pg.evaluate("(id)=>openSwapSheet(id)", ex_id); pg.wait_for_timeout(200)
    pg.click('#swapSeeAll'); pg.wait_for_timeout(200)
    pg.click('#swapSheetAll .variant-chip[data-name="%s"]' % name); pg.wait_for_timeout(400)
    pg.evaluate("typeof closeSwapSheet==='function'&&closeSwapSheet()")
def find(pg, test):
    return pg.evaluate("(t)=>{const f=new Function('x','return '+t);const x=splitDayExercises('upper-a').find(f);return x?x.id:null}", test)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, w=390, h=844)
    pre = pg.evaluate("JSON.stringify(sessions)")
    go(pg, 'training'); pg.wait_for_timeout(300)
    # ---- Old data looks exactly as before.
    first_ex = pg.evaluate("paList(paViewedDay())[0].id")
    old_progress = pg.evaluate("(()=>{renderProgressView();return document.getElementById('progressCards')?document.getElementById('progressCards').innerText:''})()")
    check('old sets: nothing in storage changed on load', pg.evaluate("JSON.stringify(sessions)") == pre)
    check('old sets: no bodyweight wording and no NaN for old weighted sets', 'BW' not in old_progress and not re.search('NaN|undefined|Infinity', old_progress))
    had = pg.evaluate("(getHistory('ab-wheel')||[]).some(e=>e.weight>0)")
    pick(pg, 'ab-wheel')
    check('a lift logged with weight before stays Weighted on its card', not had or lt_on(pg) == 'Weighted', [had, lt_on(pg)])
    if had:
        pg.click('#planActive .pa-ltb[data-t="bodyweight"]'); pg.wait_for_timeout(200); reopen(pg); pick(pg, 'ab-wheel')
        check('and a switch to Bodyweight on it sticks after a reload', lt_on(pg) == 'Bodyweight')
        pg.click('#planActive .pa-ltb[data-t="weighted"]'); pg.wait_for_timeout(200)
    # ---- 1. Pull ups with no weight.
    lat = 'lat-pulldown'
    swap_to(pg, lat, 'Pull Ups'); pick(pg, lat)
    check('Pull Ups opens on Bodyweight', lt_on(pg) == 'Bodyweight' and pg.evaluate("activeVariant(EX_BY_ID[PA.ex])") == 'Pull Ups', [lt_on(pg)])
    check('the weight box says Added weight and starts blank', 'ADDED WEIGHT' in card(pg).upper() and pg.input_value('#paW') == '')
    pg.fill('#paR', '8'); pg.dispatch_event('#paR', 'change'); pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    pick(pg, lat)
    check('logged with no weight: BW x 8', done_rows(pg)[:1] == ['BW x 8'], done_rows(pg))
    reopen(pg); pick(pg, lat)
    check('after a reload: still BW x 8', done_rows(pg)[:1] == ['BW x 8'], done_rows(pg))
    e = pg.evaluate("(id)=>sessions[id].slice(-1)[0]", lat)
    check('stored at weight 0 with its kind, never a NaN', e['weight'] == 0 and e['s1']['k'] == 'b' and e['k'] == 'b', e)
    # ---- 3. Added weight and assisted.
    pg.fill('#paW', '25'); pg.dispatch_event('#paW', 'change'); pg.fill('#paR', '6'); pg.dispatch_event('#paR', 'change'); pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    pick(pg, lat)
    check('added weight: BW plus 25 x 6', done_rows(pg)[:2] == ['BW x 8', 'BW plus 25 x 6'], done_rows(pg))
    pg.click('#planActive .pa-link:text-is("Add set")'); pg.wait_for_timeout(250)
    pg.fill('#paW', '-40'); pg.dispatch_event('#paW', 'change'); pg.fill('#paR', '6'); pg.dispatch_event('#paR', 'change'); pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    pick(pg, lat)
    check('assisted as a minus number: Assisted 40 x 6', done_rows(pg)[:3] == ['BW x 8', 'BW plus 25 x 6', 'Assisted 40 x 6'], done_rows(pg))
    s3 = pg.evaluate("(id)=>sessions[id].slice(-1)[0].s3", lat)
    check('the assisted set keeps weight 0 and the assistance apart', s3 == {'w': 0, 'r': 6, 'k': 'b', 'a': 40}, s3)
    # ---- 2. A barbell lift switched to Bodyweight, then back.
    bar = find(pg, "logTypeOf(x)==='weighted'&&x.id!=='%s'&&/Barbell|Bench|Squat|Press|Row/.test(activeVariant(x))" % lat)
    pick(pg, bar)
    pg.fill('#paW', '135'); pg.dispatch_event('#paW', 'change'); pg.fill('#paR', '5'); pg.dispatch_event('#paR', 'change'); pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    s1 = pg.evaluate("(id)=>JSON.stringify(sessions[id].slice(-1)[0].s1)", bar)
    pick(pg, bar); w_row = done_rows(pg)[:1]
    pg.click('#planActive .pa-ltb[data-t="bodyweight"]'); pg.wait_for_timeout(250)
    check('the switch moves the barbell lift to Bodyweight', lt_on(pg) == 'Bodyweight')
    check('switching changed no set', pg.evaluate("(id)=>JSON.stringify(sessions[id].slice(-1)[0].s1)", bar) == s1 and done_rows(pg)[:1] == w_row, [done_rows(pg), w_row])
    pg.fill('#paR', '12'); pg.dispatch_event('#paR', 'change'); pg.click('#paBW'); pg.wait_for_timeout(300)
    pick(pg, bar)
    check('one tap BW logs the next set with no load', done_rows(pg)[:2] == [w_row[0], 'BW x 12'], done_rows(pg))
    reopen(pg); pick(pg, bar)
    check('after a reload the switch is remembered', lt_on(pg) == 'Bodyweight')
    pg.click('#planActive .pa-ltb[data-t="weighted"]'); pg.wait_for_timeout(250)
    check('switched back to Weighted, the old weighted set is unchanged', pg.evaluate("(id)=>JSON.stringify(sessions[id].slice(-1)[0].s1)", bar) == s1 and done_rows(pg)[:1] == w_row, [done_rows(pg), w_row])
    check('and the bodyweight set still reads BW x 12', done_rows(pg)[1:2] == ['BW x 12'], done_rows(pg))
    # ---- Timed plank.
    core = 'ab-wheel'
    swap_to(pg, core, 'Weighted Plank'); pick(pg, core)
    check('the plank opens on Timed with seconds', lt_on(pg) == 'Timed' and 'SEC' in card(pg).upper(), [lt_on(pg)])
    pg.fill('#paR', '45'); pg.dispatch_event('#paR', 'change'); pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    pick(pg, core)
    check('timed set: 45 sec', done_rows(pg)[:1] == ['45 sec'], done_rows(pg))
    # ---- Progression: reps first, no weight guessed.
    t = pg.evaluate("(id)=>{const ex=EX_BY_ID[id];return bwTarget(ex,getHistory(id))}", lat)
    check('a bodyweight lift never gets a guessed weight', not t.get('weight') or t['weight'] == 25, t)
    # ---- DONE, Reopen, another bodyweight set.
    on_day(pg, lat); pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(400)
    fin = pg.evaluate("(document.getElementById('finSheet')||document.body).innerText")
    check('the finished view shows bodyweight sets in words, no NaN', not bad_text(fin), bad_text(fin)[:2])
    pg.evaluate("typeof finClose==='function'&&finClose(true)"); pg.wait_for_timeout(200)
    go(pg, 'today'); rb = pg.query_selector('#todayB .tb-reopen')
    if rb: rb.click()
    else: pg.evaluate("reopenWorkout(paViewedDay(),[todayKey()])")
    pg.wait_for_timeout(400)
    pick(pg, lat); pg.click('#planActive .pa-link:text-is("Add set")'); pg.wait_for_timeout(250)
    pg.fill('#paW', ''); pg.dispatch_event('#paW', 'change'); pg.fill('#paR', '9'); pg.dispatch_event('#paR', 'change'); pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    pick(pg, lat)
    check('after Reopen another bodyweight set logs: BW x 9', 'BW x 9' in done_rows(pg), done_rows(pg))
    # ---- Swap the bodyweight lift back to weighted.
    nm = pg.evaluate("(id)=>EX_BY_ID[id].name", lat)
    on_day(pg, lat); pg.evaluate("(id)=>openSwapSheet(id)", lat); pg.wait_for_timeout(200)
    pg.click('#swapSeeAll'); pg.wait_for_timeout(200)
    opts = pg.evaluate("[...document.querySelectorAll('#swapSheetAll .variant-chip')].map(b=>b.dataset.name)")
    check('a bodyweight lift swaps with any lift of its group, not only its own muscle', len(opts) >= 15, len(opts))
    pg.click('#swapSheetAll .variant-chip[data-name="%s"]' % nm); pg.wait_for_timeout(400); pg.evaluate("closeSwapSheet()")
    pick(pg, lat)
    check('swapped back to the weighted lift: Weighted again', lt_on(pg) == 'Weighted' and pg.evaluate("activeVariant(EX_BY_ID[PA.ex])") == nm, lt_on(pg))
    # ---- A custom Bodyweight exercise.
    pg.evaluate("typeof dismissTimer==='function'&&dismissTimer()")
    go(pg, 'quicklog'); pg.click('#qlOldBtn'); pg.click('#quicklogPicker button'); pg.wait_for_timeout(200)
    # 8.89 (add-own-lift, asked for): the add row is now always at the top and reads Add "<typed>" as your own lift; it saves in one tap, and Set its muscle group, equipment or how you log it opens the details form.
    pg.fill('#exSheetQ', 'Ring Muscle Up'); pg.wait_for_timeout(200); pg.click('#exSheetList .own-more'); pg.wait_for_timeout(200)
    check('a new exercise asks how you log it, Weighted by default', pg.evaluate("(document.querySelector('#exSheetList .pa-ltb.on')||{}).textContent") == 'Weighted')
    pg.click('#exSheetList .pa-ltb[data-t="bodyweight"]'); pg.click('#ownGroups button:text-is("Back")'); pg.click('#ownSave'); pg.wait_for_timeout(300)
    check('the Quick Log form opens on Bodyweight', pg.evaluate("(document.querySelector('#qlLt .pa-ltb.on')||{}).textContent") == 'Bodyweight')
    pg.fill('#qlReps', '5'); pg.click('#qlSaveBtn'); pg.wait_for_timeout(300)
    reopen(pg)
    cx = pg.evaluate("(JSON.parse(localStorage.getItem('monk_custom_exercises_v1')).list||[]).find(r=>r.name==='Ring Muscle Up')")
    check('after a reload the custom exercise is still Bodyweight', cx and cx.get('lt') == 'bodyweight' and pg.evaluate("logTypeOfName('Ring Muscle Up')") == 'bodyweight', cx)
    q = pg.evaluate("(id)=>sessions[id].slice(-1)[0]", cx['id'])
    check('its Quick Log set saved with no weight: BW x 5', q['weight'] == 0 and pg.evaluate("(e)=>kindEntryTxt(e)", q) == 'BW x 5', q)
    # ---- No bad text anywhere on these screens.
    texts = []
    for t in ['training', 'quicklog', 'calendar', 'today']:
        go(pg, t); pg.wait_for_timeout(250); texts.append(pg.evaluate("document.querySelector('main')?document.querySelector('main').innerText:document.body.innerText"))
    check('no NaN, undefined or dash text on Lift, Quick Log, Progress or Today', not bad_text(' '.join(texts)), bad_text(' '.join(texts))[:3])
    check('no page errors', not errs, errs[:2])
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
