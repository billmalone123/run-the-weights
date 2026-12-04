"""8.52, three fixes, done the way a user does them, at 390 on all four splits.
1. Reopen then log real sets. Same day (Done today, Reopen) and a past day (the next day, week strip, Reopen
   workout): the card resumes at the first lift with a set left with a weight in, LOG SET saves under the
   workout's own date (never today's), on a lift with sets and on one with none, DONE works again, and week
   volume, streak and PRs move by exactly the new sets.
2. Lift order. Tap each lift in turn: the lifts on screen stay in plan order every time, a finished lift keeps
   its place with a check mark, and a swapped lift keeps its slot.
3. Runs on past days. The run sheet has a day picker (today and the 14 days before it, nothing ahead). A run
   saved on Monday and Tuesday is stored under those dates and counts in this week's runs and miles. A past
   run can be edited and deleted."""
import sys, os, json, datetime; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
SPLITS = [('full-body', 3), ('upper-lower', 4), ('pplul', 5), ('arnold', 6)]
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
#  Today's planned day: lift 1 three sets, lift 2 one set, the rest none.
LOG = """(()=>{const s=JSON.parse(localStorage.getItem('monk_sessions_v1')||'{}'), t=todayKey(), w=currentTrainWeek;
  let d=splitWeekOf(w)[mondayIndex(startOfToday())];
  //  Today is a rest day on this split: move the first workout here, as Change workout does.
  if(!d||d==='rest'||(SPLIT_DAYS[d]||{}).rest){ d=splitDayIds().find(x=>splitWeekOf(w).indexOf(x)>mondayIndex(startOfToday()))||splitDayIds()[0]; cwMoveTo(d,mondayIndex(startOfToday())); }
  const xs=buildSession(d,w).list;
  [3,1].forEach((n,i)=>{const x=xs[i],e={d:t,week:w,day:d,weight:100,reps:8,s1:{w:100,r:8},failure:null,variant:x.name};if(n>1){e.s2={w:100,r:8};e.s3={w:100,r:7}}(s[x.id]=s[x.id]||[]).push(e)});
  localStorage.setItem('monk_sessions_v1',JSON.stringify(s)); return d;})()"""
#  The lift names on screen, top to bottom, in the card area and any visible day row.
ORDER = """(()=>{const out=[];document.querySelectorAll('#planActive .pa-lift-done b, #planActive .pa-card .pa-name, #plan .lift-row').forEach(el=>{
  if(!el.checkVisibility())return; const t=el.matches('.lift-row')?'row:'+el.id:el.textContent.trim();
  out.push([el.getBoundingClientRect().top+scrollY,t]);}); return out.sort((a,b)=>a[0]-b[0]).map(x=>x[1]);})()"""
PLAN = "paList(PA.day||paViewedDay()).map(x=>activeVariant(x))"
SETS = "(id)=>(JSON.parse(localStorage.monk_sessions_v1)[id]||[]).filter(e=>!e.quickLog)"
NUMS = "[weekStreak(), planWeekVolume(currentTrainWeek)]"
#  The day's entries dated today that are not the workout's own date: must stay empty.
#  The streak from what is in storage alone, as a fresh load would read it.
def fresh_streak(pg):
    return pg.evaluate("(()=>{const keep=sessions;sessions=JSON.parse(localStorage.monk_sessions_v1);try{return weekStreak()}finally{sessions=keep}})()")
def tap_lift(pg, i):
    pg.evaluate("(i)=>{const n=paList(PA.day||paViewedDay())[i];if(PA.ex===n.id&&document.getElementById('paName'))return;const b=[...document.querySelectorAll('#planActive .pa-lift-done')].find(x=>x.querySelector('b').textContent===activeVariant(n));b.click()}", i)
    pg.wait_for_timeout(200)
def log_set(pg, w=None):
    if w is not None: pg.fill('#paW', str(w)); pg.dispatch_event('#paW', 'change')
    v = pg.evaluate("PA.wLb*PA.r")
    pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    return pg.evaluate("(document.getElementById('paMsg')||{}).textContent||''"), v
with sync_playwright() as p:
    b = p.chromium.launch()
    for split, n in SPLITS:
        L = '%d day split (%s)' % (n, split)
        ctx, pg, errs = page(b, w=390, h=844)
        pg.evaluate("setSplit('%s')" % split); pg.reload(); pg.wait_for_timeout(1300)
        day = pg.evaluate(LOG); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
        ids = pg.evaluate("(d)=>buildSession(d,currentTrainWeek).list.map(x=>x.id)", day); d0 = pg.evaluate("todayKey()")
        go(pg, 'training'); pg.evaluate("(d)=>switchDay(d)", day); pg.wait_for_timeout(300)
        plan = pg.evaluate(PLAN)
        # BUG 2: tap every lift; the order on screen never changes.
        bad = []
        for i in range(len(plan)):
            tap_lift(pg, i); o = pg.evaluate(ORDER)
            if o != plan: bad.append([i + 1, o])
            if pg.evaluate("PA.ex") != ids[i]: bad.append([i + 1, 'not opened', pg.evaluate("PA.ex")])
        check(L + ': tapping each of %d lifts opens it in place, order on screen stays the plan order' % len(plan), not bad, bad[:2])
        card_in_view = pg.evaluate("(()=>{const r=document.getElementById('paName').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()")
        check(L + ': the tapped lift is scrolled into view', card_in_view)
        # Lift 1 finished: it keeps its place with a check mark while lift 4 is open.
        tap_lift(pg, 3); o = pg.evaluate(ORDER)
        ck = pg.evaluate("(n)=>{const b=[...document.querySelectorAll('#planActive .pa-lift-done')].find(x=>x.querySelector('b').textContent===n);return !!b&&!b.classList.contains('pa-lift-next')&&!!b.querySelector('.pa-ck svg')}", plan[0])
        check(L + ': a finished lift keeps its place with a check mark', o == plan and ck, o)
        # BUG 1, same day: DONE, Reopen from the Done today line, log on lift 2 (has a set) and lift 4 (none).
        pg.evaluate("(d)=>{PA.day=d;finDone();finClose(true)}", day); pg.wait_for_timeout(300)
        n0 = pg.evaluate(NUMS)
        go(pg, 'today'); pg.click('#todayB .tb-doneday .tb-reopen'); pg.wait_for_timeout(500)
        st = pg.evaluate("JSON.stringify({ex:PA.ex,slot:PA.slot,w:PA.wLb,tab:document.body.dataset.tab})")
        check(L + ': same day Reopen resumes on lift 2, set 2, a weight seeded', json.loads(st) == {'ex': ids[1], 'slot': 's2', 'w': json.loads(st)['w'], 'tab': 'training'} and json.loads(st)['w'] > 0, st)
        check(L + ': reopened day keeps the plan order', pg.evaluate(ORDER) == plan, pg.evaluate(ORDER))
        (m1, v1) = log_set(pg); tap_lift(pg, 3); (m2, v2) = log_set(pg)
        e2, e4 = pg.evaluate(SETS, ids[1]), pg.evaluate(SETS, ids[3])
        ok = [e for e in e2 if e['d'] == d0 and e.get('s2')] and [e for e in e4 if e['d'] == d0 and e.get('s1')]
        check(L + ': same day: both sets saved under today, no error', ok and m1 == '' and m2 == '', [m1, m2, e2[-1:], e4[-1:]])
        n1 = pg.evaluate(NUMS)
        check(L + ': same day: week volume grows by exactly the two new sets', abs(n1[1] - n0[1] - v1 - v2) < 1e-6, [n0, n1, v1, v2])
        check(L + ': same day: streak is what the stored sets give on a fresh load, never lower', n1[0] >= n0[0] and n1[0] == fresh_streak(pg), [n0, n1])
        pg.click('#paDoneBtn'); pg.wait_for_timeout(300)
        r = pg.evaluate("(k)=>finTimes[k]||null", d0 + '|' + day)
        check(L + ': same day: DONE works again (f: 2, card open)', r and r.get('f') == 2 and pg.evaluate("!finSheet.hidden"), r)
        pg.evaluate("finClose(true)")
        # BUG 1, past day: the next day, pick it on the week strip, Reopen workout, Open in Lift.
        pg.clock.fast_forward(24 * 3600 * 1000); pg.reload(); pg.wait_for_timeout(1500); pg.evaluate(CLOSE)
        t1 = pg.evaluate("todayKey()")
        go(pg, 'today'); si = pg.evaluate("(d)=>weekDatesOf(homeWeek()).indexOf(d)", d0)
        pg.evaluate("(i)=>selectSlot(i)", si); pg.wait_for_timeout(300)
        pg.click('#tbWork button:text-is("Reopen workout")'); pg.wait_for_timeout(500)
        go(pg, 'today'); pg.click('#tbWork button:text-is("Open in Lift")'); pg.wait_for_timeout(500)
        #  From storage alone: sets on the workout date per lift, and how many each lift has.
        cnt = pg.evaluate("(a)=>a[0].map(id=>{const e=(JSON.parse(localStorage.monk_sessions_v1)[id]||[]).filter(x=>!x.quickLog&&x.d===a[1]).pop();return [e?ALL_SLOTS.filter(k=>e[k]).length:0,shownSets(id)]})", [ids, d0])
        first = next(i for i, c in enumerate(cnt) if c[0] < c[1])
        st = json.loads(pg.evaluate("JSON.stringify({ex:PA.ex,slot:PA.slot,w:PA.wLb,day:PA.day})"))
        #  A lift never logged, with no max and no plan weight, has nothing to seed from on any day: the user types one.
        nothing_to_seed = pg.evaluate("(()=>{const ex=EX_BY_ID[PA.ex];return !latestEntry(ex.id)&&!(paTarget(ex).weight>0)})()")
        check(L + ': past day Reopen, Open in Lift: resumes on the first lift with a set left (lift %d, set %d), weight seeded' % (first + 1, cnt[first][0] + 1),
              st['ex'] == ids[first] and st['slot'] == 's%d' % (cnt[first][0] + 1) and st['day'] == day and (st['w'] > 0 or nothing_to_seed), [st, cnt])
        check(L + ': past day keeps the plan order', pg.evaluate(ORDER) == plan, pg.evaluate(ORDER))
        n2 = pg.evaluate(NUMS)
        part = next(i for i, c in enumerate(cnt) if 0 < c[0] < c[1] and i != first)   # lift 4: one set from the same day
        #  A lift with no sets on the day but earlier history, so a heavier set is a real PR.
        hist = pg.evaluate("(a)=>a.map(id=>(JSON.parse(localStorage.monk_sessions_v1)[id]||[]).some(e=>!e.quickLog&&e.weight>0))", ids)
        zero = [i for i, c in enumerate(cnt) if c[0] == 0 and i != first]
        none = max([i for i in zero if hist[i]] or zero)
        pr0 = pg.evaluate("(id)=>Math.max(0,...(JSON.parse(localStorage.monk_sessions_v1)[id]||[]).map(e=>e.weight||0))", ids[none])
        (m0, v0) = log_set(pg, 100 if nothing_to_seed else None)
        tap_lift(pg, part); (m1, v1) = log_set(pg)
        tap_lift(pg, none); (m2, v2) = log_set(pg, pr0 + 50)
        v1 += v0
        ep, en = pg.evaluate(SETS, ids[part]), pg.evaluate(SETS, ids[none])
        today_rows = [e for x in ids for e in pg.evaluate(SETS, x) if e['d'] == t1]
        check(L + ': past day: the resumed lift and lift %d (had a set) saved their next set under the workout date %s, no error' % (part + 1, d0),
              [e for e in ep if e['d'] == d0 and e.get('s%d' % (cnt[part][0] + 1))] and m0 == m1 == '', [m0, m1, ep[-1:]])
        check(L + ': past day: lift %d (no sets before) saved under %s at the new weight' % (none + 1, d0), [e for e in en if e['d'] == d0 and e.get('s1') and e['s1']['w'] > pr0] and m2 == '', [m2, en[-1:]])
        check(L + ': past day: nothing saved under today %s' % t1, not today_rows, today_rows[:2])
        n3 = pg.evaluate(NUMS)
        check(L + ': past day: week volume grows by exactly the three new sets', abs(n3[1] - n2[1] - v1 - v2) < 1e-6, [n2, n3, v1, v2])
        check(L + ': past day: streak is what the stored sets give on a fresh load, never lower', n3[0] >= n2[0] and n3[0] == fresh_streak(pg), [n2, n3])
        nm = pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", ids[none])
        hl = pg.evaluate("(d)=>finHighlights(finSession(d).items,currentTrainWeek).map(h=>({kind:h.kind,sub:h.sub||''}))", day)
        if hist[none]: check(L + ': past day: the heavier set is a weight PR in the session', any(h['kind'] == 'w' and h['sub'] == nm for h in hl), hl)
        else: check(L + ': past day: a first ever set is not called a PR', not any(h['kind'] == 'w' and h['sub'] == nm for h in hl), hl)
        pg.click('#paDoneBtn'); pg.wait_for_timeout(300)
        r = pg.evaluate("(k)=>finTimes[k]||null", d0 + '|' + day)
        check(L + ': past day: DONE works again under its own date (f: 2), card open, no today record', r and r.get('f') == 2 and 'o' not in r and pg.evaluate("!finSheet.hidden") and not pg.evaluate("(k)=>finTimes[k]&&finTimes[k].f", t1 + '|' + day), r)
        pg.evaluate("finClose(true)")
        # Swapped lift keeps its slot.
        pg.evaluate("_selSlot=null"); go(pg, 'training'); pg.evaluate("(d)=>switchDay(d)", day); pg.wait_for_timeout(300)
        pg.evaluate("""(id)=>{const ex=EX_BY_ID[id],o=swapOptions(ex),n=(o.curated.concat(o.more)).filter(x=>x!==ex.name)[0];_swapEx=id;_swapPick=n;applySwap('today');}""", ids[4] if len(ids) > 4 else ids[-1]); pg.wait_for_timeout(300)
        plan2 = pg.evaluate(PLAN); bad = []
        for i in range(len(plan2)):
            tap_lift(pg, i)
            if pg.evaluate(ORDER) != plan2: bad.append([i + 1, pg.evaluate(ORDER)])
        check(L + ': after a swap the swapped lift keeps its slot and the order never changes', plan2 != plan and len(plan2) == len(plan) and not bad, [plan2, bad[:1]])
        check(L + ': no page errors', not errs, errs)
        ctx.close()
    # BUG 3: runs on past days. Today is Thursday Nov 19 2026 (T0).
    for split, n in SPLITS:
        L = 'Runs, %d day split' % n
        ctx, pg, errs = page(b, w=390, h=844)
        pg.evaluate("setSplit('%s')" % split); pg.evaluate("localStorage.setItem('monk_run_logs_v1','{}')"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
        go(pg, 'running'); w0 = pg.evaluate("runWeekStats()")
        pg.click('#runTodayCard button'); pg.wait_for_timeout(200)
        opts = pg.evaluate("[...document.querySelectorAll('#rlDate option')].map(o=>o.value)")
        check(L + ': the day picker shows today and the 14 days before it, no future day', len(opts) == 15 and opts[0] == '2026-11-19' and opts[-1] == '2026-11-05' and pg.evaluate("document.getElementById('rlDate').value") == '2026-11-19', opts[:2] + opts[-1:])
        h = pg.evaluate("document.getElementById('rlDate').getBoundingClientRect().height")
        check(L + ': the day picker is at least 44 px tall', h >= 44, h)
        for k, dist, tm in (('2026-11-16', '3', '30:00'), ('2026-11-17', '4.5', '42:00')):
            if pg.evaluate("document.getElementById('runLogSheet').style.display") != 'flex': pg.click('#runTodayCard button'); pg.wait_for_timeout(200)
            pg.select_option('#rlDate', k); pg.fill('#rlDist', dist); pg.fill('#rlMin', tm); pg.click('#runLogSheet button:text-is("Save")'); pg.wait_for_timeout(300)
        runs = pg.evaluate("JSON.parse(localStorage.monk_run_logs_v1)")
        check(L + ': Monday and Tuesday runs are stored under their own dates, nothing under today', set(runs) == {'2026-11-16', '2026-11-17'} and runs['2026-11-16']['miles'] == 3 and runs['2026-11-17']['miles'] == 4.5, runs)
        ws = pg.evaluate("runWeekStats()")
        check(L + ': this week counts 2 runs and 7.5 miles', ws['runs'] == 2 and abs(ws['miles'] - 7.5) < 1e-9 and w0['runs'] == 0, ws)
        base = pg.evaluate("document.getElementById('runBaseSum').innerText.replace(/\\s+/g,' ')")
        check(L + ': the run base summary shows 2 runs and 7.5 mi this week', '2' in base and '7.5 mi this week' in base, base)
        dots = pg.evaluate("[...document.querySelectorAll('#dayNavRun .dn-day')].map(d=>d.classList.contains('has')&&!!d.querySelector('.dn-mark svg'))")
        check(L + ': the day strip checks Monday and Tuesday', dots[:4] == [True, True, False, False], dots)
        # Edit Monday's run from the run list.
        pg.click('.run-edit[aria-label*="Nov 16"]'); pg.wait_for_timeout(200)
        check(L + ': tapping a past run opens it to edit, on its date', pg.evaluate("document.getElementById('rlDate').value") == '2026-11-16' and pg.input_value('#rlDist') == '3' and 'Edit run' in pg.inner_text('#runLogTitle'))
        pg.fill('#rlDist', '5'); pg.click('#runLogSheet button:text-is("Save")'); pg.wait_for_timeout(300)
        runs = pg.evaluate("JSON.parse(localStorage.monk_run_logs_v1)")
        check(L + ': the edit saves under Monday, week now 9.5 miles', runs['2026-11-16']['miles'] == 5 and len(runs) == 2 and abs(pg.evaluate("runWeekStats().miles") - 9.5) < 1e-9, runs)
        # Delete Tuesday's run (8.53: deleted at once, with Undo).
        pg.click('.run-edit[aria-label*="Nov 17"]'); pg.wait_for_timeout(200)
        pg.click('#rlDel'); pg.wait_for_timeout(300)
        runs = pg.evaluate("JSON.parse(localStorage.monk_run_logs_v1)")
        check(L + ': Delete removes only Tuesday, week back to 1 run, 5 miles, Undo offered', list(runs) == ['2026-11-16'] and pg.evaluate("runWeekStats()") == {'runs': 1, 'miles': 5} and pg.is_visible('#swapToast .swap-undo'), runs)
        pg.click('#swapToast .swap-undo'); pg.wait_for_timeout(200)
        check(L + ': Undo brings Tuesday back', '2026-11-17' in pg.evaluate("JSON.parse(localStorage.monk_run_logs_v1)") and pg.evaluate("runWeekStats().runs") == 2)
        pg.click('.run-edit[aria-label*="Nov 17"]'); pg.wait_for_timeout(200); pg.click('#rlDel'); pg.wait_for_timeout(300); pg.evaluate("undoToastHide()")
        check(L + ': a future date cannot be saved', pg.evaluate("rlPickDate('2026-11-20'),_rlDate") != '2026-11-20')
        check(L + ': no page errors', not errs, errs)
        ctx.close()
    b.close()
sys.exit(1 if done() else 0)
