"""8.53, done the way a user does it, at 390 on all four splits.
1. Day navigation. On Wednesday, Run, Quick Log, Body and Lift show a day strip at the top. Tapping Monday or
   Tuesday shows "Logging for Monday Nov 16" with Back to today, and what is logged saves under that day:
   runs (week runs, miles, run base), a Quick Log set (week volume), a body weight (week average), a Lift set.
   Nothing lands on today, no future day can be picked, an older day up to 6 weeks back comes from the date
   field, leaving the screen goes back to today. Past entries can be edited and deleted with Undo.
2. Off plan: a workout finished on a rest day shows as that workout on the week strip the next day, with View
   and Reopen. Reopen, Open in Lift, LOG SET saves under the rest day's date, and DONE works again.
3. Notes and details on lift 3 opens directly under lift 3, above lift 4, in page order."""
import sys, os, json, datetime; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
#  The first rest day of the week on or after Thursday (the clock's day), as an index from Monday.
SPLITS = [('full-body', 3, 3), ('upper-lower', 4, 5), ('pplul', 5, 5), ('arnold', 6, 3)]
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
SES = "JSON.parse(localStorage.monk_sessions_v1||'{}')"
QL = "(id)=>(JSON.parse(localStorage.monk_sessions_v1||'{}')[id]||[]).filter(e=>e.quickLog)"
BW = "JSON.parse(localStorage.getItem('monk_bodyweight_v1')||'{}')"
def opts(pg, sel): return pg.evaluate("(s)=>[...document.querySelectorAll(s+' option')].map(o=>o.value)", sel)

import common
WED = datetime.datetime(2026, 11, 18, 10, 0, 0)
MON, TUE, TODAY = '2026-11-16', '2026-11-17', '2026-11-18'
def banner(pg, host): return pg.evaluate("(h)=>{const b=document.querySelector(h+' .log-banner');return b&&b.checkVisibility()?b.querySelector('span').innerText:''}", host)
def tap_day(pg, host, k): pg.click('%s .dn-day[data-k="%s"]' % (host, k)); pg.wait_for_timeout(250)
def run_save(pg, dist, mm):
    pg.click('#runTodayCard button'); pg.wait_for_timeout(200)
    pg.fill('#rlDist', dist); pg.fill('#rlMin', mm); pg.click('#runLogSheet button:text-is("Save")'); pg.wait_for_timeout(300)
RUNS = "JSON.parse(localStorage.monk_run_logs_v1||'{}')"
def nothing_today(pg):
    s = pg.evaluate(SES); r = pg.evaluate(RUNS); w = pg.evaluate(BW)
    return not [e for x in s.values() for e in x if e.get('d') == TODAY] and TODAY not in r and TODAY not in w
with sync_playwright() as p:
    b = p.chromium.launch()
    for split, n, ri in SPLITS:
        L = 'Day navigation, %d day split (%s), on Wednesday' % (n, split)
        common.T0 = WED
        ctx, pg, errs = page(b, w=390, h=844)
        common.T0 = datetime.datetime(2026, 11, 19, 10, 0, 0)
        pg.evaluate("setSplit('%s');localStorage.setItem('monk_run_logs_v1','{}')" % split); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
        pg.evaluate("for(const k of Object.keys(bodyweight))if(k>='2026-11-09')delete bodyweight[k];persistBodyweight()")
        try:
            # ---- Run
            go(pg, 'running')
            st = pg.evaluate("""(()=>{const h=document.getElementById('dayNavRun');const d=[...h.querySelectorAll('.dn-day')];const i=h.querySelector('.dn-date-in');
              return {vis:h.checkVisibility()&&h.getBoundingClientRect().top<innerHeight, n:d.length, off:d.filter(x=>x.disabled).map(x=>x.dataset.k), max:i.max, min:i.min,
                h:Math.min(...d.map(x=>x.getBoundingClientRect().height),...[...h.querySelectorAll('.dn-arr')].map(x=>x.getBoundingClientRect().height),i.getBoundingClientRect().height)}})()""")
            check(L + ': Run shows the day strip at the top without opening anything', st['vis'] and st['n'] == 7, st)
            check(L + ': Thursday to Sunday cannot be picked, the date field stops at today and goes 6 weeks back', st['off'] == ['2026-11-19', '2026-11-20', '2026-11-21', '2026-11-22'] and st['max'] == TODAY and st['min'] == '2026-10-07', st)
            check(L + ': strip days, arrows and date field are 44 px or more', st['h'] >= 44, st)
            check(L + ': on today there is no banner', banner(pg, '#dayNavRun') == '')
            tap_day(pg, '#dayNavRun', MON)
            check(L + ': tapping Monday shows Logging for Monday Nov 16', banner(pg, '#dayNavRun') == 'Logging for Monday Nov 16', banner(pg, '#dayNavRun'))
            run_save(pg, '3', '30')
            tap_day(pg, '#dayNavRun', TUE)
            check(L + ': tapping Tuesday switches the banner', banner(pg, '#dayNavRun') == 'Logging for Tuesday Nov 17')
            run_save(pg, '4.5', '42')
            r = pg.evaluate(RUNS)
            check(L + ': Monday and Tuesday runs stored under their own dates', set(r) == {MON, TUE} and r[MON]['miles'] == 3 and r[TUE]['miles'] == 4.5, r)
            ws = pg.evaluate("runWeekStats()")
            check(L + ': this week counts 2 runs, 7.5 miles', ws['runs'] == 2 and abs(ws['miles'] - 7.5) < 1e-9, ws)
            base = pg.evaluate("document.getElementById('runBaseSum').innerText.replace(/\\s+/g,' ')")
            check(L + ': run base shows 7.5 mi this week', '7.5 mi this week' in base, base)
            check(L + ': banner stays after saving', banner(pg, '#dayNavRun') == 'Logging for Tuesday Nov 17')
            # Edit Monday, then delete it with Undo.
            tap_day(pg, '#dayNavRun', MON)
            pg.click('#runTodayCard button:text-is("Edit this run")'); pg.wait_for_timeout(200)
            check(L + ': Edit opens Monday\'s run', pg.input_value('#rlDist') == '3' and pg.evaluate("_rlDate") == MON)
            pg.fill('#rlDist', '5'); pg.click('#runLogSheet button:text-is("Save")'); pg.wait_for_timeout(300)
            check(L + ': Monday edited to 5, week 9.5 miles', pg.evaluate(RUNS)[MON]['miles'] == 5 and abs(pg.evaluate("runWeekStats().miles") - 9.5) < 1e-9)
            pg.click('#runTodayCard button'); pg.wait_for_timeout(200); pg.click('#rlDel'); pg.wait_for_timeout(300)
            check(L + ': Delete removes Monday at once, Undo offered', MON not in pg.evaluate(RUNS) and pg.is_visible('#swapToast .swap-undo'))
            pg.click('#swapToast .swap-undo'); pg.wait_for_timeout(200)
            check(L + ': Undo brings Monday back', pg.evaluate(RUNS).get(MON, {}).get('miles') == 5)
            # Back to today, then leaving the screen.
            pg.click('#dayNavRun .log-banner-btn'); pg.wait_for_timeout(200)
            check(L + ': Back to today clears the banner', banner(pg, '#dayNavRun') == '' and pg.evaluate("logDay()") == TODAY)
            tap_day(pg, '#dayNavRun', TUE); go(pg, 'today'); go(pg, 'running')
            check(L + ': leaving the screen goes back to today', banner(pg, '#dayNavRun') == '' and pg.evaluate("logDay()") == TODAY)
            # Last week, an older day, a future day, too old.
            pg.click('#dayNavRun .dn-arr[aria-label="Earlier week"]'); pg.wait_for_timeout(150)
            tap_day(pg, '#dayNavRun', '2026-11-11'); run_save(pg, '2', '20')
            check(L + ': a run last Wednesday is stored there and not in this week', pg.evaluate(RUNS).get('2026-11-11', {}).get('miles') == 2 and pg.evaluate("runWeekStats().runs") == 2)
            pg.fill('#dayNavRun .dn-date-in', '2026-10-20'); pg.dispatch_event('#dayNavRun .dn-date-in', 'change'); pg.wait_for_timeout(200)
            check(L + ': the date field picks an older day', banner(pg, '#dayNavRun') == 'Logging for Tuesday Oct 20')
            pg.evaluate("setLogDay('2026-11-20','run')")
            check(L + ': a future day is refused, today stays', pg.evaluate("logDay()") == TODAY and 'not happened yet' in pg.inner_text('#dayNavRun'))
            pg.evaluate("setLogDay('2026-09-01','run')")
            check(L + ': older than 6 weeks is refused', pg.evaluate("logDay()") == TODAY)
            pg.evaluate("rlPickDate('2026-11-20')")
            check(L + ': the run sheet cannot pick a future day either', pg.evaluate("_rlDate") != '2026-11-20')
            pg.evaluate("closeRunLog()")
            # ---- Quick Log
            go(pg, 'quicklog')
            check(L + ': Quick Log shows the day strip at the top', pg.evaluate("(()=>{const h=document.getElementById('dayNavQl');return h.checkVisibility()&&h.querySelectorAll('.dn-day').length===7})()"))
            v0 = pg.evaluate("planWeekVolume(homeWeek())")
            tap_day(pg, '#dayNavQl', TUE)
            check(L + ': Quick Log banner and the log form open for Tuesday', banner(pg, '#dayNavQl') == 'Logging for Tuesday Nov 17' and pg.is_visible('#qlOld'))
            pg.evaluate("selectQuickLogLift('flat-bb-bench')"); pg.fill('#qlWeight', '135'); pg.fill('#qlReps', '5'); pg.click('#qlSaveBtn'); pg.wait_for_timeout(250)
            e = pg.evaluate(QL, 'flat-bb-bench')[-1]
            check(L + ': Quick Log set stored under Tuesday, this plan week', e['d'] == TUE and e['week'] == pg.evaluate("homeWeek()"), e)
            check(L + ': week volume grows by exactly 135 x 5', abs(pg.evaluate("planWeekVolume(homeWeek())") - v0 - 675) < 1e-6)
            pg.click('#quicklogRecent .quicklog-recent-row[data-d="%s"] .bw-act:text-is("Edit")' % TUE); pg.wait_for_timeout(200)
            pg.fill('#qlReps', '6'); pg.click('#qlSaveBtn'); pg.wait_for_timeout(250)
            q = [x for x in pg.evaluate(QL, 'flat-bb-bench') if x['d'] == TUE]
            check(L + ': Quick Log edit changes that set in place', len(q) == 1 and q[0]['reps'] == 6, q)
            pg.click('#quicklogRecent .quicklog-recent-row[data-d="%s"] .bw-act:text-is("Delete")' % TUE); pg.wait_for_timeout(200)
            check(L + ': Quick Log Delete removes it at once, Undo offered', not [x for x in pg.evaluate(QL, 'flat-bb-bench') if x['d'] == TUE] and pg.is_visible('#swapToast .swap-undo'))
            pg.click('#swapToast .swap-undo'); pg.wait_for_timeout(200)
            check(L + ': Undo brings the set back', [x for x in pg.evaluate(QL, 'flat-bb-bench') if x['d'] == TUE and x['reps'] == 6])
            pg.click('#dayNavQl .log-banner-btn'); pg.wait_for_timeout(150)
            check(L + ': Quick Log Back to today', banner(pg, '#dayNavQl') == '' and pg.evaluate("document.getElementById('qlDate').value") == TODAY)
            # ---- Body weight
            pg.evaluate("goTab('calendar');setProgView('body');scrollTo(0,0)"); pg.wait_for_timeout(300)
            check(L + ': Body shows the day strip', pg.evaluate("(()=>{const h=document.querySelector('.day-nav[data-kind=bw]');return !!h&&h.checkVisibility()})()"))
            tap_day(pg, '.day-nav[data-kind=bw]', MON)
            check(L + ': Body banner for Monday, form on Monday', banner(pg, '.day-nav[data-kind=bw]') == 'Logging for Monday Nov 16' and pg.input_value('#bwDate') == MON)
            pg.fill('#bwVal', '190.4'); pg.click('#bwForm .bw-save'); pg.wait_for_timeout(250)
            check(L + ': weight stored under Monday', pg.evaluate(BW).get(MON) == 190.4)
            check(L + ': it is this week\'s average', pg.evaluate("weekAvgWeight(todayKey())") == 190.4 and 'averages 190.4' in pg.inner_text('.bw-week'))
            check(L + ': Body banner stays after saving', banner(pg, '.day-nav[data-kind=bw]') == 'Logging for Monday Nov 16')
            pg.click("#progView .bw-row:has-text('Nov 16') .bw-act:has-text('Edit')"); pg.wait_for_timeout(200)
            pg.fill('#bwVal', '189'); pg.click('#bwForm .bw-save'); pg.wait_for_timeout(250)
            check(L + ': weight edit replaces Monday', pg.evaluate(BW).get(MON) == 189)
            pg.click("#progView .bw-row:has-text('Nov 16') .bw-act:has-text('Delete')"); pg.wait_for_timeout(200)
            check(L + ': weight delete, Undo offered', MON not in pg.evaluate(BW) and pg.is_visible('#swapToast .swap-undo'))
            pg.click('#swapToast .swap-undo'); pg.wait_for_timeout(200)
            check(L + ': Undo brings Monday\'s weight back', pg.evaluate(BW).get(MON) == 189)
            pg.click('.day-nav[data-kind=bw] .log-banner-btn'); pg.wait_for_timeout(150)
            check(L + ': Body Back to today', banner(pg, '.day-nav[data-kind=bw]') == '' and pg.input_value('#bwDate') == TODAY)
            # ---- Lift
            go(pg, 'training'); pg.evaluate("selectSlot(0)"); pg.wait_for_timeout(300)
            check(L + ': Lift banner for Monday', banner(pg, '#planActive') == 'Logging for Monday Nov 16', banner(pg, '#planActive'))
            ex = pg.evaluate("PA.ex")
            if not pg.evaluate("PA.wLb>0"): pg.fill('#paW', '100'); pg.dispatch_event('#paW', 'change')
            pg.click('#paLogBtn'); pg.wait_for_timeout(300)
            es = [e for e in pg.evaluate(SES).get(ex, []) if not e.get('quickLog')]
            check(L + ': a Lift set on Monday saves under Monday', [e for e in es if e['d'] == MON], es[-1:])
            pg.click('#planActive .log-banner-btn'); pg.wait_for_timeout(300)
            check(L + ': Lift Back to today', banner(pg, '#planActive') == '' and pg.evaluate("liftLogDate()") == TODAY)
            check(L + ': nothing at all landed on today', nothing_today(pg))
        except Exception as ex:
            check(L + ': ran to the end', False, ex)
        check(L + ': no page errors', not errs, errs[:2])
        ctx.close()
    b.close()
with sync_playwright() as p:
    b = p.chromium.launch()
    for split, n, ri in SPLITS:
        L = '%d day split (%s)' % (n, split)
        ctx, pg, errs = page(b, w=390, h=844)
        pg.evaluate("setSplit('%s')" % split); pg.reload(); pg.wait_for_timeout(1300)
        if ri > 3: pg.clock.fast_forward((ri - 3) * 86400000); pg.reload(); pg.wait_for_timeout(1300)
        pg.evaluate(CLOSE)
        t0, mon, lastwk = pg.evaluate("[todayKey(), weekDatesOf(homeWeek())[0], shiftDateKey(weekDatesOf(homeWeek())[0], -3)]")
        try:
            # ---- 2. A workout on a rest day, then the next day.
            go(pg, 'today')
            day = pg.evaluate("wsTodayDay()")
            check(L + ': today (%s) is a rest day in the plan' % t0, pg.evaluate("(i)=>splitWeekOf(homeWeek())[i]", ri) == 'rest')
            pg.click('#todayB button:has-text("Start")'); pg.wait_for_timeout(500)
            pg.click('#paLogBtn'); pg.wait_for_timeout(250); pg.click('#paLogBtn'); pg.wait_for_timeout(250)
            pg.click('#paDoneBtn'); pg.wait_for_timeout(300); pg.evaluate("finClose(true)")
            pg.clock.fast_forward(86400000); pg.reload(); pg.wait_for_timeout(1500); pg.evaluate(CLOSE)
            t1 = pg.evaluate("todayKey()")
            go(pg, 'today')
            cell = pg.evaluate("(i)=>{const c=[...document.querySelectorAll('#tbStrip .wg-day')][i];return [c.className,c.getAttribute('aria-label')]}", ri)
            check(L + ': strip shows the real workout on the rest day, done', 'done' in cell[0] and pg.evaluate("(d)=>dayWorkoutName(d)", day) in cell[1], cell)
            plan_i = pg.evaluate("(d)=>splitWeekOf(homeWeek()).indexOf(d)", day)
            if 0 <= plan_i < ri:
                pc = pg.evaluate("(i)=>[...document.querySelectorAll('#tbStrip .wg-day')][i].className", plan_i)
                check(L + ': the day it was planned on does not also show done', 'done' not in pc, pc)
            pg.click('#tbStrip .wg-day >> nth=%d' % ri); pg.wait_for_timeout(300)
            card = pg.evaluate("document.getElementById('tbWork').innerText")
            check(L + ': the rest day card shows the workout with View and Reopen', pg.evaluate("(d)=>dayWorkoutName(d)", day).upper() in card.upper() and 'View workout' in card and 'Reopen workout' in card and 'REST' not in card.split('\n')[2:3], card[:120])
            pg.click('#tbWork button:text-is("View workout")'); pg.wait_for_timeout(300)
            vw = pg.evaluate("(document.querySelector('#wsumSheet')||{}).innerText||''")
            check(L + ': View workout opens it', pg.evaluate("(d)=>dayWorkoutName(d)", day).lower() in vw.lower(), vw[:80])
            pg.evaluate("wsumClose()"); pg.wait_for_timeout(150)
            pg.click('#tbWork button:text-is("Reopen workout")'); pg.wait_for_timeout(500)
            go(pg, 'today'); pg.click('#tbWork button:text-is("Open in Lift")'); pg.wait_for_timeout(500)
            st = pg.evaluate("[PA.day, PA.ex, document.body.dataset.tab, liftLogDate()]")
            check(L + ': Reopen, Open in Lift: Lift shows the workout, logging to %s' % t0, st[0] == day and st[1] and st[2] == 'training' and st[3] == t0, st)
            ex = st[1]
            before = len([e for e in pg.evaluate(SES).get(ex, []) if not e.get('quickLog')])
            if not pg.evaluate("PA.wLb>0"): pg.fill('#paW', '100'); pg.dispatch_event('#paW', 'change')
            pg.click('#paLogBtn'); pg.wait_for_timeout(300)
            m = pg.evaluate("(document.getElementById('paMsg')||{}).textContent||''")
            es = [e for e in pg.evaluate(SES).get(ex, []) if not e.get('quickLog')]
            check(L + ': LOG SET saves under the rest day %s, no error' % t0, m == '' and [e for e in es if e['d'] == t0 and e.get('day') == day], [m, es[-1:]])
            check(L + ': nothing saved under today %s' % t1, not [e for x in pg.evaluate(SES).values() for e in x if e.get('d') == t1 and not e.get('quickLog')])
            pg.click('#paDoneBtn'); pg.wait_for_timeout(300)
            r = pg.evaluate("(k)=>finTimes[k]||null", t0 + '|' + day)
            check(L + ': DONE works again (f: 2 on the rest day)', r and r.get('f') == 2 and not r.get('o'), r)
            pg.evaluate("finClose(true)")
        except Exception as ex:
            check(L + ': part 2 ran to the end', False, ex); pg.evaluate(CLOSE)
        try:
            # ---- 3. Notes and details on lift 3.
            pg.evaluate("_selSlot=null"); go(pg, 'training'); pg.wait_for_timeout(200)
            lst = pg.evaluate("paList(PA.day||paViewedDay()).map(x=>[x.id,activeVariant(x)])")
            pg.evaluate("(n)=>[...document.querySelectorAll('.pa-lift-done')].find(x=>x.querySelector('b').textContent===n).click()", lst[2][1]); pg.wait_for_timeout(250)
            pg.click('#planActive button:text-is("Notes and details")'); pg.wait_for_timeout(300)
            pos = pg.evaluate("""(a)=>{const card=document.querySelector('#planActive .pa-card'), row=document.getElementById('row-'+a[0]),
              next=[...document.querySelectorAll('.pa-lift-done')].find(x=>x.querySelector('b').textContent===a[1]);
              const F=Node.DOCUMENT_POSITION_FOLLOWING, rc=card.getBoundingClientRect(), rr=row.getBoundingClientRect(), rn=next?next.getBoundingClientRect():null;
              return {name:document.getElementById('paName').textContent, vis:row.checkVisibility(), dom:!!(card.compareDocumentPosition(row)&F)&&(!next||!!(row.compareDocumentPosition(next)&F)),
                gap:Math.round(rr.top-rc.bottom), below:rr.top>=rc.bottom-1, above_next:!rn||rr.bottom<=rn.top+1}}""", [lst[2][0], lst[3][1] if len(lst) > 3 else ''])
            check(L + ': Notes and details on lift 3 sits directly under lift 3 and above lift 4 (page order)',
                  pos['name'] == lst[2][1] and pos['vis'] and pos['dom'] and pos['below'] and pos['above_next'] and pos['gap'] < 40, pos)
            pg.click('#planActive button:text-is("Hide details")'); pg.wait_for_timeout(250)
            check(L + ': Hide details puts lift 4 back right under the card', pg.evaluate("!document.getElementById('paAfter') && !document.getElementById('row-'+%s).checkVisibility()" % json.dumps(lst[2][0])))
        except Exception as ex:
            check(L + ': part 3 ran to the end', False, ex); pg.evaluate(CLOSE)
        check(L + ': no page errors', not errs, errs[:2])
        ctx.close()
    b.close()
sys.exit(1 if done() else 0)
