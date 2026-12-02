"""8.46 item 3b: every swap list holds every exercise for the muscle group, whether or not it is used in another slot, with an Already in tag. Personal order (logged in the last 8 weeks, then swap usage from monk_swap_usage_v1, then the usual order), Your usual over the top 3 only with history. Usage counts on a logged set, never on a tap. Sets never change."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
LIST = """(id)=>{ openSwapSheet(id); const top=[...document.querySelectorAll('#swapSheetTop .swap-row')].map(b=>({n:b.dataset.name,dup:(b.querySelector('.swap-dup')||{}).textContent||''}));
  const usual=!!document.querySelector('#swapSheetTop .swap-usual');
  showAllSwaps(); const all=[...document.querySelectorAll('#swapSheetAll .variant-chip[data-name]')].map(b=>({n:b.dataset.name,dup:(b.querySelector('.swap-dup')||{}).textContent||''})); closeSwapSheet(); return {top, all, usual}; }"""
SWAP = "(a)=>{ _swapEx=a[0]; _swapPick=a[1]; applySwap(a[2]||'keep'); return activeVariant(EX_BY_ID[a[0]]); }"
def names(r): return [x['n'] for x in r['top'] + r['all']]
def dup(r, n): return ([x['dup'] for x in r['top'] + r['all'] if x['n'] == n] or [''])[0]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, w=390, h=844)
    go(pg, 'training'); pg.wait_for_timeout(400)
    before = pg.evaluate("localStorage.getItem('monk_sessions_v1')")
    # Complete by muscle group.
    chest = pg.evaluate("EXERCISES.filter(o=>o.muscle==='chest'&&o.day!=='anchor'&&o.id!=='flat-bb-bench'&&!isHiddenName(o.name)).map(o=>o.name)")
    r = pg.evaluate(LIST, 'flat-bb-bench')
    got = [normalize for normalize in names(r)]
    miss = pg.evaluate("(a)=>a[0].filter(n=>!a[1].some(m=>normName(m)===normName(n)))", [chest, got])
    check('bench slot lists every chest exercise, flyes included', not miss, miss)
    # A lift used in slot 1 still shows in slot 2's list, tagged.
    pg.evaluate(SWAP, ['flat-bb-bench', 'Incline Dumbbell Press'])
    r = pg.evaluate(LIST, 'incline-bb-bench')
    check('a lift used in Upper A still shows in the Upper B incline list', 'Incline Dumbbell Press' in names(r), names(r)[:6])
    check('it carries Already in Upper A', dup(r, 'Incline Dumbbell Press') == 'Already in Upper A', dup(r, 'Incline Dumbbell Press'))
    # A lift moved to another slot shows again in its old slot's list.
    pg.evaluate(SWAP, ['incline-bb-bench', 'Flat Barbell Bench Press'])
    r = pg.evaluate(LIST, 'flat-bb-bench')
    check('the moved bench shows again in its old slot list', 'Flat Barbell Bench Press' in names(r), names(r)[:6])
    check('tagged Already in Upper B', dup(r, 'Flat Barbell Bench Press') == 'Already in Upper B', dup(r, 'Flat Barbell Bench Press'))
    check('swaps changed no logged set', pg.evaluate("localStorage.getItem('monk_sessions_v1')") == before)
    # Taps never count.
    pg.evaluate(SWAP, ['flat-bb-bench', 'Floor Press', 'today'])
    pg.evaluate("openSwapSheet('flat-bb-bench');pickSwap('Smith Machine Bench Press');closeSwapSheet()")
    check('picking and swapping count nothing', pg.evaluate("JSON.stringify(loadSwapUsage())") == '{}', pg.evaluate("JSON.stringify(loadSwapUsage())"))
    # A logged set on the swapped lift counts once per set.
    pg.evaluate("""(()=>{const d=splitDayIds().filter(d=>splitDayExercises(d).some(x=>x.id==='flat-bb-bench'))[0];localStorage.setItem(LAST_DAY_KEY,d);PA.day=null;renderPlanActive();
      PA.ex='flat-bb-bench';PA.slot='s1';PA.key=null;renderPlanActive();PA.wLb=95;PA.r=8;paLog();})()"""); pg.wait_for_timeout(300)
    check('a logged set on Floor Press counts 1', pg.evaluate("loadSwapUsage()['Floor Press']") == 1, pg.evaluate("JSON.stringify(loadSwapUsage())"))
    pg.evaluate("PA.ex='flat-bb-bench';PA.slot='s1';PA.key=null;renderPlanActive();PA.wLb=100;PA.r=8;paLog()"); pg.wait_for_timeout(300)
    check('editing a logged set does not count again', pg.evaluate("loadSwapUsage()['Floor Press']") == 1, pg.evaluate("JSON.stringify(loadSwapUsage())"))
    # Ordering follows usage when nothing is logged lately.
    pg.evaluate("localStorage.setItem('monk_swap_usage_v1',JSON.stringify({v:1,n:{'Smith Machine Bench Press':9,'Machine Chest Press':4}}))")
    order = pg.evaluate("personalOrder(['Dumbbell Bench Press','Machine Chest Press','Smith Machine Bench Press','Pec Dec Machine'])")
    check('usage counts order the list (9 then 4, then the usual order)', order == ['Smith Machine Bench Press', 'Machine Chest Press', 'Dumbbell Bench Press', 'Pec Dec Machine'], order)
    order = pg.evaluate("personalOrder(['Smith Machine Bench Press','Incline Barbell Bench Press'])")
    check('logged in the last 8 weeks beats swap usage', order[0] == 'Incline Barbell Bench Press', order)
    r = pg.evaluate(LIST, 'flat-bb-bench')
    check('Your usual shows over the top 3 with history', r['usual'])
    # Backup carries usage.
    bk = pg.evaluate("(()=>{let out=null;const o=URL.createObjectURL,a=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){};URL.createObjectURL=function(bl){out=bl;return 'blob:x'};exportData();URL.createObjectURL=o;HTMLAnchorElement.prototype.click=a;return out?out.text():null})()")
    check('backup carries swap usage', json.loads(bk).get('swapUsage', {}).get('Smith Machine Bench Press') == 9)
    check('no page errors', not errs, errs); ctx.close()
    # No data: the usual order, no Your usual.
    ctx, pg, errs = page(b, w=390, h=844, seed=False)
    pg.evaluate("setSplit('upper-lower')"); go(pg, 'training')
    r = pg.evaluate(LIST, 'flat-bb-bench')
    plain = pg.evaluate("(()=>{const ex=EX_BY_ID['flat-bb-bench'],o=swapOptions(ex);return o.curated.concat(o.more)})()")
    check('no history: popularity order unchanged', pg.evaluate("(a)=>JSON.stringify(personalOrder(a))===JSON.stringify(a)", plain))
    check('no history: no Your usual label', not r['usual'])
    check('no page errors, no data', not errs, errs)
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
