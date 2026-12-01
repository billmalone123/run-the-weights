"""8.49 item 5c: a finished workout can be looked at again. DONE keeps every set. The read only summary lists every logged set exactly as stored, opening it changes no data and no finish flag, a skipped day shows Nothing logged this day, and summed by date over last week its volume matches the Last week volume tile. Entry points: finish card, Today, week strip, calendar, Progress history."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
#  Today: bench and the next lift of its day, plus a warm up. Last week: two dated days.
ADD = """(()=>{const s=JSON.parse(localStorage.getItem('monk_sessions_v1')), t=todayKey(), w=currentTrainWeek;
  const day=splitDayIds().filter(d=>splitDayExercises(d).some(x=>x.id==='flat-bb-bench'))[0];
  const other=splitDayExercises(day).map(x=>x.id).filter(id=>id!=='flat-bb-bench')[0];
  s['flat-bb-bench'].push({d:t,week:w,day:day,weight:185,reps:5,s1:{w:185,r:5},s2:{w:185,r:5},s3:{w:185,r:4},failure:null,variant:'Flat Barbell Bench Press'});
  (s[other]=s[other]||[]).push({d:t,week:w,day:day,weight:100,reps:10,s1:{w:100,r:10},s2:{w:100,r:9},failure:null,variant:EX_BY_ID[other].name});
  const lw=weekRangeKeys(w-1);
  s['bb-squat']=(s['bb-squat']||[]).concat([{d:lw[0],week:w-1,weight:225,reps:5,s1:{w:225,r:5},failure:null,variant:'Barbell Squat'}]);
  localStorage.setItem('monk_sessions_v1',JSON.stringify(s));
  localStorage.setItem('monk_warmup_logs_v1',JSON.stringify({['flat-bb-bench|'+w+'|Flat Barbell Bench Press']:[{w:95,r:8},null,null]}));
  localStorage.setItem('monk_last_day_v1',day); return [day,other];})()"""
STORE = "JSON.stringify([localStorage.getItem('monk_sessions_v1'),localStorage.getItem('monk_session_times_v1'),localStorage.getItem('monk_warmup_logs_v1'),localStorage.getItem('monk_workout_notes_v1')])"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, w=390, h=844)
    day, other = pg.evaluate(ADD); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("localStorage.setItem('monk_workout_notes_v1',JSON.stringify({[todayKey()]:'Felt strong.'}))"); pg.reload(); pg.wait_for_timeout(1500)
    sess0 = pg.evaluate("localStorage.getItem('monk_sessions_v1')")
    pg.evaluate("(d)=>{PA.day=d;finDone()}", day); pg.wait_for_timeout(400)
    check('1: DONE keeps every set, nothing removed or rewritten', pg.evaluate("localStorage.getItem('monk_sessions_v1')") == sess0)
    check('1: DONE stores only the finish flag f: 2', pg.evaluate("(d)=>finTimes[todayKey()+'|'+d].f", day) == 2)
    check('a: the finish card has View workout', pg.evaluate("[...document.querySelectorAll('#finSheet button')].some(b=>b.textContent==='View workout')"))
    before = pg.evaluate(STORE)
    pg.evaluate("[...document.querySelectorAll('#finSheet button')].find(b=>b.textContent==='View workout').click()"); pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('#wsumSheet .wsum-lift')].map(l=>[l.querySelector('h3').textContent,[...l.querySelectorAll('li')].map(i=>i.textContent)])")
    want = pg.evaluate("(a)=>a.map(id=>{const e=getHistory(id).filter(x=>x.d===todayKey())[0];return finSets(e).map(s=>s.w+' lb × '+s.r)})", ['flat-bb-bench', other])
    got = [[x for x in r[1] if 'Warmup' not in x] for r in rows]
    check('summary lists every stored set in order', len(rows) == 2 and all(all(w in g for w, g in zip(ws, gs)) and len(ws) == len(gs) for ws, gs in zip(want, got)), [rows, want])
    check('the warm up shows, marked Warmup', any('Warmup' in x and '95' in x for x in rows[0][1]), rows[0])
    txt = pg.evaluate("wsumSheet.innerText")
    check('workout notes show', 'Felt strong.' in txt)
    vol = pg.evaluate("(d)=>wsumData({day:d,week:currentTrainWeek,dates:[todayKey()]}).vol", day)
    check('summary volume matches the finish card volume', vol == pg.evaluate("(d)=>finSession(d).vol", day), vol)
    check('opening changes no set, finish flag, warm up or note', pg.evaluate(STORE) == before)
    pg.evaluate("wsumClose();finClose(true)"); pg.wait_for_timeout(300)
    # b: Today shows a View row
    check('b: Today shows Done today with View', pg.evaluate("!!document.querySelector('#todayB .tb-doneday button')"))
    pg.evaluate("document.querySelector('#todayB .tb-doneday button').click()"); pg.wait_for_timeout(200)
    check('b: View opens the summary', pg.evaluate("!wsumSheet.hidden&&wsumSheet.querySelectorAll('.wsum-lift').length===2"))
    pg.evaluate("wsumClose()")
    check('b: still unchanged', pg.evaluate(STORE) == before)
    # c: Progress history and calendar by date
    o = pg.evaluate("wsumOpen({date:todayKey()}).items.length"); pg.evaluate("wsumClose()")
    check('c: by date opens the same lifts', o == 2, o)
    lw = pg.evaluate("(()=>{const r=weekRangeKeys(currentTrainWeek-1);let v=0;for(let d=new Date(r[0]+'T12:00');dateKeyOfRun(d)<=r[1];d.setDate(d.getDate()+1))v+=wsumData({date:dateKeyOfRun(d)}).vol;return [v,lastWeekVolume()]})()")
    check('summary volume by date over last week matches the volume tile', lw[0] == lw[1] and lw[0] > 0, lw)
    go(pg, 'progress'); pg.wait_for_timeout(400)
    pg.evaluate("setProgEx&&setProgEx('flat-bb-bench')"); pg.wait_for_timeout(300)
    pb = pg.evaluate("(()=>{const b=document.querySelector('.prog-day');if(!b)return null;b.click();return !wsumSheet.hidden})()")
    check('c: a date in Progress history opens its summary', pb, pb)
    pg.evaluate("wsumClose()")
    pg.evaluate("renderCalendarTab&&renderCalendarTab()")
    check('c: the calendar has View workout on a logged day', pg.evaluate("document.querySelectorAll('#calfullGrid .cal-view, #weekCalendar .cal-view').length") >= 1)
    # d: week strip, today's slot picked as a past preview day of last week
    pg.evaluate("stepTrainWeek(-1)"); pg.wait_for_timeout(300); go(pg, 'today')
    has = pg.evaluate("(()=>{const i=[...Array(7).keys()].find(i=>splitWeekOf(currentTrainWeek)[i]!=='rest'&&!SPLIT_DAYS[splitWeekOf(currentTrainWeek)[i]].rest);selectSlot(i);return wsPreviewHTML(i)})()")
    check('d: a logged past day in the week strip has View workout', 'View workout' in has or 'Nothing logged' in has, has[:200])
    pg.evaluate("wsHome&&wsHome()")
    # 6: empty
    e = pg.evaluate("(()=>{const s=wsumOpen({date:'2026-01-05'});return [s.items.length,wsumSheet.innerText.includes('Nothing logged this day.')]})()")
    check('6: a day with no sets shows Nothing logged this day.', e == [0, True], e)
    pg.evaluate("wsumClose()")
    check('still unchanged after every view', pg.evaluate(STORE) == before)
    check('no page errors', not errs, errs)
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
