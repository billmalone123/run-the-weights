"""8.47 small fixes. 1: the Today volume tile is this plan week's working set volume, in the lifter's unit."""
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
    b.close()
sys.exit(1 if done() else 0)
