"""8.47 small fixes. 1: the Today volume tile is this plan week's working set volume, in the lifter's unit. 2: Progress strip, one stat font and size, nothing cut off or wrapped at 320, 390 and 430. 3: the Note rows are 44 px tap targets that focus the field, and a focused note stays clear of the tab bar and the keyboard. 4: Change Training Plan starts at week 1 with the last logged weights, no old set collides with the new weeks, and every set is kept."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
#  Plan week 7 (index 6): two bench sets 100 x 5 and 100 x 4 (900), a Quick Log
#  set 50 x 10 dated in the week (500), a late week 6 entry dated this week
#  (must not count), and a warm up (lives in warmupLogs, must not count).
ADD = """(()=>{const r=weekRangeKeys(currentTrainWeek), s=JSON.parse(localStorage.getItem('monk_sessions_v1'));
  s['flat-bb-bench'].push({d:r[0],week:currentTrainWeek,weight:100,reps:5,s1:{w:100,r:5},s2:{w:100,r:4},failure:null,variant:'Flat Barbell Bench Press'});
  (s['bb-squat']=s['bb-squat']||[]).push({d:r[0],week:currentTrainWeek-1,weight:300,reps:5,s1:{w:300,r:5},failure:null,variant:'Barbell Squat'});
  (s['ez-bar-curl']=s['ez-bar-curl']||[]).push({d:r[0],ts:1,week:currentTrainWeek,weight:50,reps:10,quickLog:true});
  localStorage.setItem('monk_sessions_v1',JSON.stringify(s));
  localStorage.setItem('monk_warmup_logs_v1',JSON.stringify({'flat-bb-bench':[{d:r[0],week:currentTrainWeek,sets:[{w:45,r:10}]}]}));
  return r;})()"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, w=390, h=844)
    go(pg, 'today')
    v0 = pg.evaluate("planWeekVolume(currentTrainWeek)")
    tiles = pg.evaluate("[...document.querySelectorAll('.tb-tile')].map(t=>t.innerText)")
    check('1: no sets this plan week, no volume tile', v0 == 0 and not any('This week' in t for t in tiles), [v0, tiles])
    before = pg.evaluate("localStorage.getItem('monk_sessions_v1')")
    pg.evaluate(ADD); pg.reload(); pg.wait_for_timeout(1500); go(pg, 'today')
    v = pg.evaluate("planWeekVolume(currentTrainWeek)")
    check('1: working sets of this plan week only, Quick Log by date: 900 plus 500', v == 1400, v)
    t = pg.evaluate("[...document.querySelectorAll('.tb-tile')].map(t=>t.textContent.replace(/\\s+/g,' '))")
    check('1: tile reads This week 1,400 lbs working set volume', any('This week' in x and '1,400 lbs' in x and 'working set volume' in x for x in t), t)
    pg.evaluate("localStorage.setItem('monk_weight_unit_v1','kg')"); pg.reload(); pg.wait_for_timeout(1500); go(pg, 'today')
    vk = pg.evaluate("planWeekVolume(currentTrainWeek)")
    exp = pg.evaluate("wNum(100)*9 + wNum(50)*10")
    check('1: kg sums each set in kg', abs(vk - exp) < 1e-6 and 630 < vk < 640, [vk, exp])
    t = pg.evaluate("[...document.querySelectorAll('.tb-tile')].map(t=>t.textContent.replace(/\\s+/g,' '))")
    check('1: kg tile shows kg', any(('{:,} kg'.format(round(vk))) in x for x in t), t)
    check('1: no page errors', not errs, errs); ctx.close()
    for W in [320, 390, 430]:
        ctx, pg, errs = page(b, w=W, h=900); go(pg, 'progress'); pg.wait_for_timeout(600)
        for setup in ['', "localStorage.setItem('monk_weight_unit_v1','kg');location.reload()"]:
            if setup: pg.evaluate(setup); pg.wait_for_timeout(1800); go(pg, 'progress'); pg.wait_for_timeout(500)
            v = pg.evaluate("[...document.querySelectorAll('.prog-tile-v')].map(e=>[e.textContent,e.scrollWidth<=e.clientWidth,getComputedStyle(e).fontFamily.split(',')[0],getComputedStyle(e).fontSize,Math.round(e.getBoundingClientRect().height)])")
            tag = '%d%s' % (W, ' kg' if setup else '')
            check('2: %s every stat fits on one line' % tag, len(v) == 3 and all(x[1] and x[4] <= 24 for x in v), v)
            check('2: %s one stat font and size' % tag, len(set((x[2], x[3]) for x in v)) == 1 and 'Antonio' in v[0][2], v)
            l = pg.evaluate("[...document.querySelectorAll('.prog-tile-l')].map(e=>e.scrollWidth<=e.clientWidth)")
            check('2: %s labels are not cut off' % tag, all(l), l)
            fit = pg.evaluate("[...document.querySelectorAll('.prog-tile')].every(t=>{const r=t.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth})")
            check('2: %s tiles stay on screen' % tag, fit)
        check('2: %d no page errors' % W, not errs, errs); ctx.close()
    # 3. Notes.
    ctx, pg, errs = page(b, w=390, h=844); go(pg, 'training'); pg.wait_for_timeout(500)
    pg.evaluate("paToggle('details')"); pg.wait_for_timeout(300)
    lab = pg.evaluate("(()=>{const l=document.querySelector('label[for=workoutNote]');l.scrollIntoView({block:'center'});const r=l.getBoundingClientRect();return [r.height,r.width]})()")
    check('3: Workout notes row is 44 px tall and full width', lab[0] >= 44 and lab[1] >= 300, lab)
    lw = pg.evaluate("document.querySelector('label[for=workoutNote]').getBoundingClientRect().width")
    pg.locator('label[for=workoutNote]').click(position={'x': lw - 12, 'y': 22}); pg.wait_for_timeout(200)
    check('3: a tap at the far end of the row focuses the note', pg.evaluate("document.activeElement.id") == 'workoutNote')
    pg.evaluate("document.activeElement.blur();scrollTo(0,0)")
    #  8.51: with details open, Show more is hidden (the details already show), so the note row is measured where it is.
    btn = pg.evaluate("(()=>{const b=[...document.querySelectorAll('.card-foot-btn[data-panel=show-more]')].filter(x=>x.offsetParent)[0];let w;if(b){b.scrollIntoView({block:'center'});b.click();w=b.closest('.lift-row').querySelector('.lift-note-label')}else w=[...document.querySelectorAll('.lift-row .lift-note-label')].filter(x=>x.offsetParent)[0];return w?w.getBoundingClientRect().height:0})()")
    check('3: the lift Your note row is 44 px tall', btn >= 44, btn)
    # Keyboard: shrink the viewport the way the keyboard does, then focus.
    pg.set_viewport_size({'width': 390, 'height': 420}); pg.wait_for_timeout(200)
    pg.evaluate("scrollTo(0,0)"); pg.focus('#workoutNote'); pg.wait_for_timeout(700)
    r = pg.evaluate("(()=>{const r=workoutNote.getBoundingClientRect(),t=document.querySelector('.tabbar').getBoundingClientRect();return [r.top,r.bottom,innerHeight,t.top]})()")
    check('3: with the keyboard up the focused note is fully in view and above the tab bar', r[0] >= 0 and r[1] <= r[2] and r[1] <= r[3], r)
    check('3: no page errors', not errs, errs); ctx.close()
    # 4. Change Training Plan.
    import json as _j
    ctx, pg, errs = page(b, w=390, h=844)
    pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('monk_sessions_v1'));s['flat-bb-bench'].push({d:'2026-11-19',week:6,weight:70,reps:8,s1:{w:70,r:8},failure:null,variant:'Flat Barbell Bench Press'});localStorage.setItem('monk_sessions_v1',JSON.stringify(s))})()")
    pg.reload(); pg.wait_for_timeout(1500)
    before = pg.evaluate("localStorage.getItem('monk_sessions_v1')")
    lasts = pg.evaluate("Object.keys(sessions).filter(id=>EX_BY_ID[id]).map(id=>{const l=latestEntry(id);return [id,l.weight]})")
    check('4: no plan change yet, no plan start', pg.evaluate("planStart()") is None)
    pg.evaluate("confirmChangePlan('ppl')"); pg.wait_for_timeout(500)
    check('4: the new plan is on week 1', pg.evaluate("currentTrainWeek") == 0)
    pg.reload(); pg.wait_for_timeout(1500)
    check('4: still week 1 after a reload (old sets do not pull it back)', pg.evaluate("currentTrainWeek") == 0, pg.evaluate("currentTrainWeek"))
    check('4: every set kept, nothing rewritten', pg.evaluate("localStorage.getItem('monk_sessions_v1')") == before)
    bad = pg.evaluate("(l)=>l.filter(x=>{const ex=EX_BY_ID[x[0]];const t=effectiveTarget(ex,getHistory(x[0]));return activeVariant(ex)===ex.name&&t.weight!==x[1]})", lasts)
    check('4: week 1 weight is each lift\'s last logged weight', not bad, bad[:5])
    check('4: bench carries 70, logged today before the change', pg.evaluate("effectiveTarget(EX_BY_ID['flat-bb-bench'],getHistory('flat-bb-bench')).weight") == 70)
    coll = pg.evaluate("Object.keys(sessions).filter(id=>EX_BY_ID[id]&&entryForWeek(getHistory(id),0,EX_BY_ID[id],true))")
    check('4: no old set shows as logged in the new week 1', not coll, coll)
    pg.evaluate("go=0"); go(pg, 'progress')
    check('4: History still lists the old lifts', pg.evaluate("loggedLiftIds().length") >= len(lasts) - 1, pg.evaluate("loggedLiftIds().length"))
    # Log week 1 in the new plan, then week 2 builds on it.
    pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('monk_sessions_v1'));s['flat-bb-bench'].push({d:'2026-11-20',week:0,weight:90,reps:8,s1:{w:90,r:8},failure:null,variant:'Flat Barbell Bench Press'});localStorage.setItem('monk_sessions_v1',JSON.stringify(s))})()")
    pg.reload(); pg.wait_for_timeout(1500)
    e = pg.evaluate("(()=>{const e=entryForWeek(getHistory('flat-bb-bench'),0,EX_BY_ID['flat-bb-bench'],true);return e&&[e.d,e.weight]})()")
    check('4: the new week 1 set is the one week 1 shows', e == ['2026-11-20', 90], e)
    pg.evaluate("setCurrentWeek(2)")
    check('4: week 2 builds on the new week 1 (90 plus 3 percent is 95)', pg.evaluate("effectiveTarget(EX_BY_ID['flat-bb-bench'],getHistory('flat-bb-bench')).weight") == 95)
    bk = pg.evaluate("(()=>{let out=null;const o=URL.createObjectURL,a=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){};URL.createObjectURL=function(bl){out=bl;return 'blob:x'};exportData();URL.createObjectURL=o;HTMLAnchorElement.prototype.click=a;return out?out.text():null})()")
    ps = _j.loads(bk).get('planStart')
    check('4: backup carries the plan start', ps and ps['date'] == '2026-11-19' and '6|Flat Barbell Bench Press' in ps['old'], ps)
    check('4: no page errors', not errs, errs); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
