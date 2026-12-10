"""8.90 timed sets. Plank, Side Plank, Hollow Hold, Dead Hang and Copenhagen Plank join the library as Time lifts
(Wall Sit and the weighted planks already were). A Time set shows its target seconds and a Start button; the
stopwatch counts from a stored start time, so a locked screen or a reload keeps it right, and the alert at the
target fires only while the app is open. Stop logs the seconds, or they can be typed. A set logged with its
target adds 5 seconds next time once every set met it; older sets keep the old rule. e1RM skips Time sets,
Progress shows the best hold, and the cards read 3 x 45 sec. Backups carry the target; old backups restore."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
DUMP = "JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]))"
NAV = ('monk_mode_last_tab_v1', 'monk_mode_last_day_v1')
def stored(pg): return [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in NAV]
def card(pg): return pg.inner_text('#planActive .pa-frame')
def plank_card(pg):
    core = pg.evaluate("(()=>{for(const d of splitDayIds())for(const x of splitDayExercises(d))if(x.muscle==='core')return [d,x.id];})()")
    pg.evaluate("a=>{switchDay(a[0]);openSwapSheet(a[1]);pickSwap('Plank');applySwap('keep');closeSwapSheet()}", core); pg.wait_for_timeout(300)
    go(pg, 'training'); pg.evaluate("a=>{switchDay(a[0]);renderPlanActive();paPickEx(a[1])}", core); pg.wait_for_timeout(300)
    return core
LOCK = "()=>{window._vib=0;navigator.vibrate=function(){window._vib++;return true};window.playBeep=function(){}}"
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- an existing profile: nothing stored changes ----------
    ctx, pg, errs = page(b, 390, 844)
    d0 = stored(pg)
    go(pg, 'training'); pg.wait_for_timeout(300); go(pg, 'progress'); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(1500)
    check('existing profile: opening Lift and Progress changes nothing stored', stored(pg) == d0)
    check('existing profile: no stopwatch key', pg.evaluate("localStorage.getItem('monk_hold_timer_v1')") is None)
    check('existing profile: no page errors', not errs, errs[:2]); ctx.close()

    ctx, pg, errs = page(b, 390, 844)
    # ---------- catalog ----------
    lts = pg.evaluate("['Plank','Side Plank','Hollow Hold','Dead Hang','Copenhagen Plank','Wall Sit','Weighted Plank'].map(n=>logTypeOfName(n))")
    check('the hold lifts are Time lifts', lts == ['timed'] * 7, lts)
    check('ids stay unique and the old plank id is still Weighted Plank', pg.evaluate("(function(){var s={};return EXERCISES.every(function(e){if(s[e.id])return false;s[e.id]=1;return true;})&&EXERCISES.filter(function(e){return e.id==='plank';})[0].name==='Weighted Plank';})()"))
    check('Plank, Dead Hang and Hollow Hold are found by search', pg.evaluate("liftSearch('plank')[0]") == 'Plank' and pg.evaluate("liftSearch('dead hang')[0]") == 'Dead Hang' and pg.evaluate("liftSearch('hollow')[0]") == 'Hollow Hold')
    rl = pg.evaluate("['Barbell Squat','Pull Ups','Ab Wheel Rollout','Hanging Leg Raise','Farmer Carry'].map(n=>logTypeOfName(n))")
    check('reps lifts are not Time lifts', 'timed' not in rl, rl)
    # ---------- the set card ----------
    core = plank_card(pg); ex = core[1]
    t = card(pg)
    check('a Time set shows its target seconds and Start', 'Target 30 sec' in t and pg.is_visible('#paHoldGo') and 'SEC' in t.upper(), t[:160])
    check('the Start button is at least 44 px tall', pg.evaluate("document.getElementById('paHoldGo').getBoundingClientRect().height") >= 44)
    pg.evaluate(LOCK)
    pg.click('#paHoldGo'); pg.wait_for_timeout(300)
    check('Start runs the stopwatch from a stored start time', pg.is_visible('#paHoldT') and json.loads(pg.evaluate("localStorage.getItem('monk_hold_timer_v1')"))['at'] > 0)
    check('the card says the alert works only while the app is open', 'sounds only while the app is open' in card(pg))
    # Simulated lock: the page is hidden while 45 seconds pass.
    pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>'hidden'});HOLD.at-=45000;holdSave();holdTick()}")
    check('locked: no vibration or sound at the target', pg.evaluate("window._vib") == 0 and pg.evaluate("HOLD.hit") == 1)
    pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>'visible'});holdTick()}")
    shown = pg.inner_text('#paHoldT')
    check('unlocked: the time is right (45 seconds or more)', re.match(r'0:4[5-9]', shown) is not None, shown)
    check('and says the target was reached, still no late alert', 'Target reached' in card(pg) and pg.evaluate("window._vib") == 0)
    pg.reload(); pg.wait_for_timeout(1500)
    check('after a reload the stopwatch is still running on the same set', pg.is_visible('#paHoldT') and re.match(r'0:4[5-9]|0:5', pg.inner_text('#paHoldT')) is not None, pg.inner_text('#planActive')[:120] if pg.query_selector('#planActive') else None)
    pg.click('#paHoldStop'); pg.wait_for_timeout(400)
    s1 = pg.evaluate("id=>sessions[id].slice(-1)[0].s1", ex)
    check('Stop logs the seconds as a Time set with its target', s1['k'] == 't' and s1['r'] >= 45 and s1['t'] == 30 and s1['w'] == 0, s1)
    check('the stopwatch key is gone after Stop', pg.evaluate("localStorage.getItem('monk_hold_timer_v1')") is None)
    # Alert while open: set 2 reaches its target with the app showing.
    pg.evaluate(LOCK)
    pg.click('#paHoldGo'); pg.wait_for_timeout(200)
    pg.evaluate("()=>{HOLD.at-=30000;holdSave();holdTick()}")
    check('open: one vibration at the target', pg.evaluate("window._vib") == 1)
    pg.click('#planActive .pa-hold-x'); pg.wait_for_timeout(250)
    check('Cancel logs nothing and shows the inputs again', pg.evaluate("id=>sessions[id].slice(-1)[0].s2", ex) is None and pg.is_visible('#paHoldGo'))
    # Typed seconds.
    pg.fill('#paR', '33'); pg.click('#paLogBtn'); pg.wait_for_timeout(400)
    s2 = pg.evaluate("id=>sessions[id].slice(-1)[0].s2", ex)
    check('typed seconds log too, with the target', s2 and s2['r'] == 33 and s2['k'] == 't' and s2['t'] == 30, s2)
    # ---------- progression ----------
    nxt = pg.evaluate("id=>{var w=currentTrainWeek;currentTrainWeek=w+2;var t=paTarget(EX_BY_ID[id]);currentTrainWeek=w;return t}", ex)
    check('every set met 30 sec: next time aims for 35 sec', nxt['reps'] == 35 and 'Every set reached 30 sec' in nxt['msg'], nxt)
    miss = pg.evaluate("""id=>{var e=EX_BY_ID[id];return bwTarget(e,[{d:'2026-11-10',week:currentTrainWeek-1,weight:0,reps:31,k:'t',variant:'Plank',
        s1:{w:0,r:31,k:'t',t:35},s2:{w:0,r:28,k:'t',t:35}}])}""", ex)
    check('a set short of the target: the same target again', miss['reps'] == 35 and 'again' in miss['msg'], miss)
    old = pg.evaluate("""id=>{var e=EX_BY_ID[id];return bwTarget(e,[{d:'2026-11-10',week:currentTrainWeek-1,weight:0,reps:10,k:'t',variant:'Plank',
        s1:{w:0,r:10,k:'t'},s2:{w:0,r:9,k:'t'}}])}""", ex)
    check('older sets with no target keep the old rule', old['msg'] == 'Last time 10 sec. Aim for 10 sec.' or old['msg'].startswith('Last time 10 sec.'), old)
    rp = pg.evaluate("()=>{var e=EX_BY_ID['flat-bb-bench'];return effectiveTarget(e,getHistory(e.id)).reps}")
    check('a reps lift target is a rep count, untouched', isinstance(rp, int) and 1 <= rp <= 20, rp)
    # ---------- charts and e1RM ----------
    check('e1RM skips Time sets', pg.evaluate("id=>sessions[id].every(e=>!e.k||entryBestE1rm(e)===0)", ex))
    det = pg.evaluate("id=>progDetailHTML(id,EX_BY_ID[id],liftEntries(id))", ex)
    check('Progress shows the best hold in seconds', re.search(r'Best</span><span class="prog-stat-v">4[5-9] sec|Best</span><span class="prog-stat-v">5\d sec', det) is not None, det[:200])
    # ---------- cards ----------
    same = pg.evaluate("rdSetTxt(rdBest([{k:'t',w:0,r:45},{k:'t',w:0,r:45},{k:'t',w:0,r:45}]))")
    mixed = pg.evaluate("rdSetTxt(rdBest([{k:'t',w:0,r:45},{k:'t',w:0,r:40}]))")
    check('cards: three equal holds read 3 x 45 sec', same == '3 x 45 sec', same)
    check('cards: unequal holds read the best, 45 sec', mixed == '45 sec', mixed)
    rows = pg.evaluate("storyRows(rdBuild({items:[{id:'x',name:'Plank',sets:[{k:'t',w:0,r:45},{k:'t',w:0,r:45},{k:'t',w:0,r:45}],others:[]}]}))")
    check('the story card row reads Plank 3 x 45 sec', rows and rows[0]['n'] == 'Plank' and rows[0]['v'] == '3 x 45 sec', rows)
    check('a weighted set still reads 185 x 5', pg.evaluate("rdSetTxt(rdBest([{w:185,r:5},{w:185,r:5}]))") == '185 x 5')
    # ---------- custom Time lift ----------
    pg.evaluate("openExSheet('session')"); pg.fill('#exSheetQ', 'Bear Crawl Freeze'); pg.wait_for_timeout(200)
    pg.click('#exSheetList .own-more'); pg.wait_for_timeout(200)
    check('create your own lift: Reps (Weighted) is the default', pg.evaluate("(document.querySelector('#exSheetList .pa-ltb.on')||{}).dataset.t") == 'weighted')
    pg.click('#exSheetList .pa-ltb[data-t="timed"]'); pg.click('#ownSave'); pg.wait_for_timeout(300)
    check('a custom Time lift is saved as Time', pg.evaluate("(cxLib.find(r=>r.name==='Bear Crawl Freeze')||{}).lt") == 'timed' and pg.evaluate("logTypeOfName('Bear Crawl Freeze')") == 'timed')
    pg.evaluate("closeExSheet()")
    # ---------- export and restore ----------
    data = json.loads(pg.evaluate("JSON.stringify(buildBackupData())"))
    sets = [e for e in data['sessions'][ex] if e.get('k') == 't'][-1]
    check('the backup carries Time sets with their target', sets['s1'].get('t') == 30 and sets['s2'].get('t') == 30)
    check('no page errors so far', not errs, errs[:2]); ctx.close()
    ctx, pg, errs = page(b, 390, 844, seed=False)
    pg.evaluate("d=>applyBackupData(d)", data); pg.wait_for_timeout(600)
    back = pg.evaluate("id=>(sessions[id]||[]).filter(e=>e.k==='t').slice(-1)[0]", ex)
    check('restored: the Time sets and targets are back', back and back['s1']['t'] == 30 and back['s2']['r'] == 33, back)
    check('restored: the custom Time lift is still Time', pg.evaluate("logTypeOfName('Bear Crawl Freeze')") == 'timed')
    old = json.load(open(os.path.join(HERE, '..', 'fixtures', 'block-complete-backup.json')))
    pg.evaluate("d=>applyBackupData(d)", old); pg.wait_for_timeout(600)
    check('an old backup restores', pg.evaluate("Object.keys(sessions).length") > 0)
    pg.reload(); pg.wait_for_timeout(1500); go(pg, 'training'); pg.wait_for_timeout(300)
    check('restore: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
