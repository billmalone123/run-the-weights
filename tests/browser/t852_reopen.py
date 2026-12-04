"""8.50 Undo and Reopen workout. DONE and Finish for today are no longer a dead end. On all four splits: DONE
then Reopen leaves every key in storage identical except the finish flags, DONE works again, streak and volume
are not double counted, Undo shows for 10 seconds on any screen and puts the exact flags back. Reopen from the
summary screen and from Today. Block done goes away on Reopen before START BLOCK 2; after it Reopen is disabled
with a short message. DONE has clear space from Share to Story, See your progress and View workout at 390."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
SPLITS = [('full-body', 3), ('upper-lower', 4), ('pplul', 5), ('arnold', 6)]
#  Every lift of today's planned day logged today, three sets each.
LOGDAY = """(()=>{const s=JSON.parse(localStorage.getItem('monk_sessions_v1')||'{}'), t=todayKey(), w=currentTrainWeek;
  const day=splitWeekOf(w)[mondayIndex(startOfToday())];
  const d=(day&&day!=='rest'&&!(SPLIT_DAYS[day]||{}).rest)?day:splitDayIds()[0];
  splitDayExercises(d).forEach((x,i)=>{(s[x.id]=s[x.id]||[]).push({d:t,week:w,day:d,weight:100+i*5,reps:8,s1:{w:100+i*5,r:8},s2:{w:100+i*5,r:8},s3:{w:100+i*5,r:7},failure:null,variant:x.name});});
  localStorage.setItem('monk_sessions_v1',JSON.stringify(s)); return d;})()"""
#  Every key but the finish flags, and the last viewed tab and day, which any navigation sets.
ALL = "JSON.stringify(Object.keys(localStorage).filter(k=>k!=='monk_session_times_v1'&&k!=='monk_mode_last_day_v1'&&k!=='monk_mode_last_tab_v1'&&k!=='monk_fin_undo_v1').sort().map(k=>[k,localStorage.getItem(k)]))"
REC = "(d)=>JSON.stringify(JSON.parse(localStorage.getItem('monk_session_times_v1')||'{}')[todayKey()+'|'+d]||null)"
NUMS = "(d)=>[weekStreak(), planWeekVolume(currentTrainWeek), lastWeekVolume(), finSession(d).vol, finSession(d).sets]"
TOAST = "(()=>{const t=document.getElementById('finUndo');return !!t&&t.style.display!=='none'&&getComputedStyle(t).display!=='none'?t.innerText.replace(/\\s+/g,' ').trim():''})()"
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
with sync_playwright() as p:
    b = p.chromium.launch()
    for split, n in SPLITS:
        ctx, pg, errs = page(b, w=390, h=844)
        pg.evaluate("setSplit('%s')" % split); pg.reload(); pg.wait_for_timeout(1300)
        day = pg.evaluate(LOGDAY); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
        go(pg, 'today')
        all0, rec0, nums0, dt0 = pg.evaluate(ALL), pg.evaluate(REC, day), pg.evaluate(NUMS, day), pg.evaluate("doneToday()")
        L = '%d day split (%s)' % (n, split)
        # DONE, then Undo inside 10 seconds, on another screen.
        pg.evaluate("(d)=>{PA.day=d;finDone()}", day); pg.wait_for_timeout(300)
        check(L + ': DONE stores f: 2 and the day is done', json.loads(pg.evaluate(REC, day)).get('f') == 2 and day in pg.evaluate("doneToday()"))
        check(L + ': Workout finished. Undo shows over the finish card', pg.evaluate(TOAST) == 'Workout finished. Undo', pg.evaluate(TOAST))
        pg.evaluate("finClose(true)"); go(pg, 'training'); go(pg, 'progress'); pg.clock.run_for(6000); pg.wait_for_timeout(100)
        check(L + ': Undo survives leaving the screen (6 s, Progress)', pg.evaluate(TOAST) == 'Workout finished. Undo')
        pg.click('#finUndo button'); pg.wait_for_timeout(300)
        check(L + ': Undo restores the exact previous flag record', pg.evaluate(REC, day) == rec0 and pg.evaluate("doneToday()") == dt0, [pg.evaluate(REC, day), rec0])
        check(L + ': Undo changes no other storage', pg.evaluate(ALL) == all0)
        # DONE, Undo expires after 10 seconds.
        pg.evaluate("(d)=>{PA.day=d;finDone();finClose(true)}", day); pg.clock.run_for(10500); pg.wait_for_timeout(100)
        check(L + ': after 10 seconds Undo is gone and does nothing', pg.evaluate(TOAST) == '' and pg.evaluate("finUndo()") is False and json.loads(pg.evaluate(REC, day)).get('f') == 2)
        nums1 = pg.evaluate(NUMS, day)
        # Reopen from the finished day row on Today, one tap.
        go(pg, 'today')
        btn = pg.evaluate("(()=>{const b=document.querySelector('#todayB .tb-doneday .tb-reopen');if(!b)return null;const r=b.getBoundingClientRect();return [b.textContent,Math.round(r.width),Math.round(r.height)]})()")
        check(L + ': Today: the finished day row has Reopen, 44 px', btn and btn[0] == 'Reopen' and btn[1] >= 44 and btn[2] >= 44, btn)
        pg.click('#todayB .tb-doneday .tb-reopen'); pg.wait_for_timeout(400)
        r = json.loads(pg.evaluate(REC, day))
        check(L + ': Reopen: storage identical except the finish flags', pg.evaluate(ALL) == all0)
        check(L + ': Reopen: f cleared, o: 1, the day is active on Lift', 'f' not in r and r.get('o') == 1 and day not in pg.evaluate("doneToday()") and pg.evaluate("document.body.dataset.tab") == 'training' and pg.evaluate("PA.day||paViewedDay()") == day, [r, pg.evaluate("PA.day")])
        check(L + ': Reopen: no Undo toast, nothing locked', pg.evaluate(TOAST) == '' and not pg.evaluate("(d)=>{const r=weekRangeKeys(currentTrainWeek);return dayDoneOn(d,currentTrainWeek,r[0],r[1])}", day))
        # DONE works again; nothing counted twice.
        pg.evaluate("(d)=>{PA.day=d;finDone()}", day); pg.wait_for_timeout(300)
        r = json.loads(pg.evaluate(REC, day))
        check(L + ': DONE works again: card opens, f: 2, no o', pg.evaluate("!finSheet.hidden") and r.get('f') == 2 and 'o' not in r, r)
        check(L + ': streak, week volume, last week volume, session volume and sets not double counted', pg.evaluate(NUMS, day) == nums0 == nums1, [nums0, pg.evaluate(NUMS, day)])
        # Reopen from the summary screen.
        pg.evaluate("[...document.querySelectorAll('#finSheet button')].find(b=>b.textContent==='View workout').click()"); pg.wait_for_timeout(300)
        check(L + ': summary: Reopen workout shows', pg.evaluate("!!document.getElementById('wsumReopen')&&!wsumReopen.disabled"))
        pg.click('#wsumReopen'); pg.wait_for_timeout(400)
        check(L + ': summary Reopen: storage identical, day active, sheets closed', pg.evaluate(ALL) == all0 and json.loads(pg.evaluate(REC, day)).get('o') == 1 and pg.evaluate("wsumSheet.hidden&&finSheet.hidden"))
        check(L + ': after Reopen the day shows no Reopen on Today', (go(pg, 'today') or True) and not pg.evaluate("!!document.querySelector('#todayB .tb-reopen')"))
        # Finish for today: Undo and Reopen too.
        pg.evaluate("(d)=>finishForToday(d)", day); pg.wait_for_timeout(200)
        check(L + ': Finish for today stores f: 1 and shows Undo', json.loads(pg.evaluate(REC, day)).get('f') == 1 and pg.evaluate(TOAST) == 'Workout finished. Undo')
        pg.click('#finUndo button'); pg.wait_for_timeout(200)
        r2 = json.loads(pg.evaluate(REC, day))
        check(L + ': Undo after Finish puts the reopened record back exactly (o: 1, no f)', r2.get('o') == 1 and 'f' not in r2, r2)
        check(L + ': no page errors', not errs, errs)
        ctx.close()
    # DONE spacing on the finish card and the workout screen at 390.
    ctx, pg, errs = page(b, w=390, h=844)
    day = pg.evaluate(LOGDAY); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    go(pg, 'training'); pg.evaluate("(d)=>{switchDay(d);renderPlanActive()}", day); pg.wait_for_timeout(300)
    gw = pg.evaluate("""(()=>{const d=document.querySelector('#paDoneBtn, #paFinishBtn');if(!d)return null;const a=d.getBoundingClientRect();
      return Math.min(...[...document.querySelectorAll('#planActive button')].filter(b=>b!==d&&b.offsetParent).map(b=>{const r=b.getBoundingClientRect();
      return r.bottom<=a.top?a.top-r.bottom:r.top>=a.bottom?r.top-a.bottom:(r.right<=a.left?a.left-r.right:r.left>=a.right?r.left-a.right:-1)}))})()""")
    check('390: workout screen DONE has 14 px or more from any other button', gw is not None and gw >= 14, gw)
    pg.evaluate("(d)=>{PA.day=d;finDone()}", day); pg.wait_for_timeout(300)
    g = pg.evaluate("""(()=>{const d=document.querySelector('#finSheet .fin-done').getBoundingClientRect();
      return ['#finShareBtn','#finProgBtn','#finSheet .fin-view'].map(s=>{const r=document.querySelector(s).getBoundingClientRect();return [s, Math.round(Math.max(r.top-d.bottom, d.top-r.bottom))]})})()""")
    check('390: finish card DONE has 24 px or more from Share to Story, See your progress and View workout', all(x[1] >= 24 for x in g), g)
    pg.screenshot(path=shot('852-finish-card-390.png'))
    check('spacing: no page errors', not errs, errs); ctx.close()
    # Block done: Reopen before START BLOCK 2 removes it; after, Reopen is disabled with a message.
    BS = open(os.path.join(HERE, 'block_seed.js')).read()
    ctx, pg, errs = page(b, 390, 844, seed=False)
    pg.on('dialog', lambda d: d.accept())
    pg.evaluate(BS, {}); pg.reload(); pg.wait_for_timeout(1500); pg.evaluate(CLOSE); go(pg, 'today')
    card = "!!document.querySelector('#tbWork.tb-block #blkHead')&&blkHead.textContent==='Block 1 done'"
    check('block: Block 1 done shows', pg.evaluate(card))
    last = pg.evaluate("""(()=>{const w=currentTrainWeek,r=weekRangeKeys(w);let best=null;
      Object.keys(sessions).forEach(id=>sessions[id].forEach(e=>{if(e&&e.week===w&&e.d>=r[0]&&e.d<=r[1]&&e.day&&(!best||e.d>best[0]))best=[e.d,e.day]}));return best})()""")
    pg.evaluate("(x)=>{PA.day=x[1];const t=todayKey;todayKey=()=>x[0];try{finDone()}finally{todayKey=t};finClose(true)}", last); pg.wait_for_timeout(300)
    all0 = pg.evaluate(ALL)
    check('block: DONE on the last day keeps Block done', pg.evaluate(card), last)
    pg.evaluate("(x)=>wsumOpen({day:x[1],week:currentTrainWeek,dates:[x[0]]})", last); pg.wait_for_timeout(200)
    pg.click('#wsumReopen'); pg.wait_for_timeout(400); go(pg, 'today')
    check('block: Reopen before START BLOCK 2 removes Block done', not pg.evaluate(card) and not pg.evaluate("blockEnded()"))
    check('block: that Reopen changes no set or other storage', pg.evaluate(ALL) == all0)
    pg.evaluate("(x)=>{PA.day=x[1];const t=todayKey;todayKey=()=>x[0];try{finDone()}finally{todayKey=t};finClose(true)}", last); pg.wait_for_timeout(300); go(pg, 'today')
    check('block: DONE again brings Block done back', pg.evaluate(card))
    pg.evaluate("startBlock()"); pg.wait_for_timeout(300)
    arch = pg.evaluate("localStorage.getItem('monk_split_history_v1')")
    pg.evaluate("(x)=>wsumOpen({date:x[0]})", last); pg.wait_for_timeout(200)
    st = pg.evaluate("(()=>{const b=document.getElementById('wsumReopen'),m=document.getElementById('wsumReopenWhy');return [!!b&&b.disabled,m?m.textContent:'']})()")
    check('block: after START BLOCK 2, Reopen is disabled with a short message', st == [True, 'Block 1 is closed, so this workout cannot be reopened.'], st)
    t0 = pg.evaluate("localStorage.getItem('monk_session_times_v1')")
    check('block: reopening that workout does nothing', pg.evaluate("(x)=>reopenWorkout(x[1],[x[0]])", last) is False and pg.evaluate("localStorage.getItem('monk_session_times_v1')") == t0 and pg.evaluate("localStorage.getItem('monk_split_history_v1')") == arch)
    check('block: no page errors', not errs, errs); ctx.close()
    # Backups: o round trips, and the previous build's cleaner drops it without losing a set.
    ctx, pg, errs = page(b, 390, 844)
    day = pg.evaluate(LOGDAY); pg.reload(); pg.wait_for_timeout(1300)
    pg.evaluate("(d)=>{PA.day=d;finDone();finClose(true);reopenWorkout(d,[todayKey()])}", day)
    r = pg.evaluate("(d)=>finCleanTimes(JSON.parse(JSON.stringify(finTimes)))[todayKey()+'|'+d]", day)
    check('backup: the reopened marker survives a clean (backup and restore path)', r.get('o') == 1 and 'f' not in r, r)
    check('backup: no page errors', not errs, errs); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
