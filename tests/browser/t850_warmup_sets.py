"""8.50 item 7: warmup sets. Scheme by lift type, easy week, bar floor, duplicate steps skipped, kg and lb, first lift of each pattern only, Short mode, the row with checkboxes and Skip warmup, the Settings toggle. A ticked warmup is stored apart (warmupLogs, wu: 1) and every reader of sets ignores it: PRs, finish card and share image, volume, the 70 percent done rule, carryover targets, block max estimates, Progress and History. DONE with warmups only opens nothing. Backups with and without the flag restore."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
P = "(a)=>JSON.stringify(warmupPlan(EX_BY_ID[a[0]],a[1],a[2]).map(x=>[Math.round(wNum(x.w)*10)/10,x.r]))"
READERS = """(d)=>JSON.stringify({s:localStorage.getItem('monk_sessions_v1'), fin:finSession(d).sets, finVol:finSession(d).vol, vol:lastWeekVolume(),
  done:dayLiftsOn(d,currentTrainWeek,weekRangeKeys(currentTrainWeek)[0],weekRangeKeys(currentTrainWeek)[1]),
  tgt:paList(d).map(x=>effectiveTarget(x,getHistory(x.id)).weight), block:JSON.stringify(blockProposal(sessions)), lifts:loggedLiftIds(),
  bench:liftEntries('flat-bb-bench').length})"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, w=390, h=844)
    go(pg, 'training'); pg.wait_for_timeout(500)
    # Scheme by lift type (lb).
    check('barbell, 8 reps: 40 percent x 6, 80 percent x 3', pg.evaluate(P, ['bb-squat', 200, 8]) == '[[80,6],[160,3]]')
    check('barbell, 5 reps or fewer adds 60 percent x 4', pg.evaluate(P, ['deadlift', 300, 5]) == '[[120,6],[180,4],[240,3]]', pg.evaluate(P, ['deadlift', 300, 5]))
    check('bench and overhead press are barbell lifts', pg.evaluate(P, ['flat-bb-bench', 200, 8]) == '[[80,6],[160,3]]' and pg.evaluate(P, ['standing-ohp', 100, 5]) == '[[45,6],[60,4],[80,3]]', pg.evaluate(P, ['standing-ohp', 100, 5]))
    check('dumbbell compound: one set at 50 percent x 8', pg.evaluate(P, ['db-bench', 120, 8]) == '[[60,8]]')
    check('machine compound: one set at 50 percent x 8', pg.evaluate(P, ['leg-press', 300, 10]) == '[[150,8]]')
    check('isolation, bodyweight and core: none', all(pg.evaluate(P, [i, 200, 8]) == '[]' for i in ['leg-ext', 'pull-up', 'ab-wheel', 'cable-crunch']))
    check('bar floor 45 lb and duplicate steps skipped', pg.evaluate(P, ['bb-squat', 60, 5]) == '[[45,6],[50,3]]', pg.evaluate(P, ['bb-squat', 60, 5]))
    check('no step at or over the working weight', pg.evaluate(P, ['bb-squat', 45, 5]) == '[]')
    pg.evaluate("localStorage.setItem('monk_weight_unit_v1','kg')"); pg.reload(); pg.wait_for_timeout(1500)
    kg = pg.evaluate(P, ['bb-squat', pg.evaluate("wToLb(100)"), 8])
    check('kg: rounds to 2.5 kg', kg == '[[40,6],[80,3]]', kg)
    kg2 = pg.evaluate(P, ['bb-squat', pg.evaluate("wToLb(30)"), 5])
    check('kg: floor at the 20 kg bar, duplicates skipped', kg2 == '[[20,6],[25,3]]', kg2)
    pg.evaluate("localStorage.setItem('monk_weight_unit_v1','lb')"); pg.reload(); pg.wait_for_timeout(1500); go(pg, 'training'); pg.wait_for_timeout(400)
    # First lift of each pattern only.
    day = pg.evaluate("PA.day")
    firsts = pg.evaluate("(d)=>{const l=paList(d);return l.filter(x=>warmupFirst(x,l)).map(x=>x.pattern)}", day)
    check('only the first lift of each movement pattern gets a warmup', len(firsts) == len(set(firsts)) and len(firsts) >= 1, firsts)
    # Row on the card.
    pg.evaluate("(d)=>{const l=paList(d);PA.ex=l.filter(x=>warmupFirst(x,l))[0].id;PA.slot=null;PA.key=null;renderPlanActive()}", day)
    ex = pg.evaluate("PA.ex")
    row = pg.evaluate("(()=>{const d=document.getElementById('paWu');return d?[d.open,d.querySelector('summary').textContent,d.querySelectorAll('input[type=checkbox]').length]:null})()")
    check('a collapsed Warmup, N sets row above the first working set', row and row[0] is False and row[1].startswith('Warmup, ') and row[2] >= 1, row)
    pos = pg.evaluate("(()=>{const w=document.getElementById('paWu'),f=document.querySelector('.pa-frame');return !!(w.compareDocumentPosition(f)&Node.DOCUMENT_POSITION_FOLLOWING)})()")
    check('the row sits before set 1', pos)
    col = pg.evaluate("(()=>{const w=document.getElementById('paWu');return [...w.querySelectorAll('*')].concat([w]).map(e=>getComputedStyle(e)).some(c=>/242, 85, 44/.test(c.color+c.backgroundColor+c.borderColor))})()")
    check('no persimmon on the warmup row', not col)
    tgt = pg.evaluate("(id)=>{const x=EX_BY_ID[id];return [PA.wLb, effectiveTarget(x,getHistory(x.id)).weight]}", ex)
    first = pg.evaluate("(()=>{const ex=EX_BY_ID[PA.ex];return warmupPlan(ex,PA.wLb,PA.r)[0].w})()")
    check('the warmup follows the card weight (item 2 rule: last logged on a normal week, Plan line beside it)', tgt[0] > 0 and first == pg.evaluate("(w)=>Math.max(warmupKind(EX_BY_ID[PA.ex])==='barbell'?45:0,roundLoad(w*0.4))", tgt[0]), [tgt, first])
    # Ticking stores apart and changes no reader.
    before = pg.evaluate(READERS, day)
    pg.evaluate("document.getElementById('paWu').open=true"); pg.wait_for_timeout(100)
    pg.evaluate("document.querySelectorAll('#paWu input[type=checkbox]').forEach(c=>c.click())"); pg.wait_for_timeout(200)
    wl = pg.evaluate("JSON.parse(localStorage.getItem('monk_warmup_logs_v1'))[warmupKey(EX_BY_ID[PA.ex])]")
    check('a ticked warmup is stored flagged wu: 1, apart from sets', wl and all(x is None or x.get('wu') == 1 for x in wl) and any(wl), wl)
    after = json.loads(pg.evaluate(READERS, day)); bf = json.loads(before)
    for k, label in [('s', 'stored sets'), ('fin', 'finish card sets'), ('finVol', 'finish card and share image volume'), ('vol', 'volume tile'), ('done', 'the 70 percent done rule'), ('tgt', 'carryover targets'), ('block', 'block max estimates'), ('lifts', 'Progress lift list'), ('bench', 'History entries')]:
        check('warmups do not change ' + label, after[k] == bf[k], [bf[k], after[k]] if k != 's' else '')
    pg.evaluate("PA.day=PA.day;finDone()"); pg.wait_for_timeout(300)
    check('DONE with warmups only opens nothing and marks nothing', pg.evaluate("!document.getElementById('finSheet')||finSheet.hidden") and pg.evaluate("(d)=>!(finTimes[todayKey()+'|'+d]&&finTimes[todayKey()+'|'+d].f===2)", day))
    check('the Done button is not shown for warmups only', not pg.evaluate("!!document.getElementById('paDoneBtn')"))
    # Heavier than the old max: no PR.
    pg.evaluate("""(()=>{sessions['flat-bb-bench']=[{d:'2026-11-02',week:3,weight:100,reps:5,s1:{w:100,r:5},failure:null,variant:'Flat Barbell Bench Press'}];
      warmupLogs['flat-bb-bench|'+currentTrainWeek+'|Flat Barbell Bench Press']=[{w:160,r:3,wu:1},null,null];})()""")
    pr = pg.evaluate("""(()=>{const e={d:todayKey(),week:currentTrainWeek,weight:95,reps:5,s1:{w:95,r:5},variant:'Flat Barbell Bench Press'};
      return JSON.stringify(finHighlights([{name:'Flat Barbell Bench Press',sets:finSets(e),others:getHistory('flat-bb-bench')}],currentTrainWeek))})()""")
    check('a warmup heavier than the old max makes no PR', pr == '[]', pr)
    # Skip and the Settings toggle.
    go(pg, 'training'); pg.wait_for_timeout(400)
    pg.evaluate("(d)=>{const l=paList(PA.day);PA.ex=l.filter(x=>warmupFirst(x,l))[0].id;PA.slot=null;renderPlanActive()}", day)
    pg.evaluate("paWuSkip()")
    check('Skip warmup hides the row', not pg.evaluate("!!document.getElementById('paWu')"))
    pg.evaluate("PA.wuSkip={};renderPlanActive()")
    check('Settings toggle is on by default', pg.evaluate("warmupShown()&&warmupToggleBtn.getAttribute('aria-checked')==='true'"))
    pg.evaluate("toggleWarmupShown()")
    check('Show warmup sets off hides the row', not pg.evaluate("!!document.getElementById('paWu')") and pg.evaluate("warmupToggleBtn.getAttribute('aria-checked')") == 'false')
    pg.evaluate("toggleWarmupShown()")
    check('turned back on, the row returns', pg.evaluate("!!document.getElementById('paWu')"))
    # Easy week.
    pg.evaluate("setCurrentWeek(4)"); pg.wait_for_timeout(300); go(pg, 'training'); pg.wait_for_timeout(300)
    ez = pg.evaluate("(()=>{const l=paList(PA.day),ex=l.filter(x=>warmupFirst(x,l))[0],t=effectiveTarget(ex,getHistory(ex.id));return [isDeloadWeek(currentTrainWeek),t.weight,warmupPlan(ex,t.weight,t.reps).map(x=>x.w)]})()")
    check('easy week: warmups come from the lighter easy week weight', ez[0] and ez[2] and ez[2][-1] < ez[1], ez)
    pg.evaluate("setCurrentWeek(7)")
    # Short mode.
    sh = pg.evaluate("(()=>{const d=PA.day;toggleShortDay(d);const l=paList(d);const f=l.filter(x=>warmupFirst(x,l)).map(x=>x.pattern);toggleShortDay(d);return [l.length,f.length,new Set(f).size]})()")
    check('Short mode: still the first lift of each pattern in the shorter list', sh[1] == sh[2] and sh[1] >= 1, sh)
    check('no page errors', not errs, errs); ctx.close()
    # Restore with and without the flag.
    for flag in [True, False]:
        ctx, pg, errs = page(b, w=390, h=844)
        bk = json.loads(pg.evaluate("(()=>{let out=null;const o=URL.createObjectURL,a=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){};URL.createObjectURL=function(bl){out=bl;return 'blob:x'};exportData();URL.createObjectURL=o;HTMLAnchorElement.prototype.click=a;return out?out.text():null})()"))
        w = {'w': 95, 'r': 8}
        if flag: w['wu'] = 1
        bk['warmupLogs'] = {'flat-bb-bench|6|Flat Barbell Bench Press': [w, None, None]}
        s0 = json.dumps(bk['sessions'], sort_keys=True)
        fp = '/private/tmp/claude-501/-Users-billmalone-Desktop-monk-mode/9bb5ec77-137f-431e-9a98-68195bf7e18b/scratchpad/probe/wu_%d.json' % flag
        open(fp, 'w').write(json.dumps(bk))
        pg.evaluate("document.querySelectorAll('.rest-modal-overlay').forEach(m=>m.style.display='none');openSettingsModal()"); pg.wait_for_timeout(200)
        pg.set_input_files('#settingsModal input[type=file]', fp)
        pg.wait_for_timeout(1500)
        got = pg.evaluate("JSON.parse(localStorage.getItem('monk_warmup_logs_v1')||'{}')")
        check('restore %s the flag: warmups load' % ('with' if flag else 'without'), got.get('flat-bb-bench|6|Flat Barbell Bench Press', [None])[0] == w, got)
        check('restore %s the flag: sets unchanged' % ('with' if flag else 'without'), json.dumps(pg.evaluate("JSON.parse(localStorage.getItem('monk_sessions_v1'))"), sort_keys=True) == s0)
        check('restore %s the flag: no page errors' % ('with' if flag else 'without'), not errs, errs)
        ctx.close()
    b.close()
sys.exit(1 if done() else 0)
