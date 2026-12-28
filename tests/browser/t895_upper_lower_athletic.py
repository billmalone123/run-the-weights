"""8.95 Upper Lower Athletic, a 4 day preset (asked for). Mon Upper Heavy, Tue Lower Heavy, Thu Upper Volume,
Fri Athletic Lower. The plan sets its own sets and reps while it is active; a set count changed on it is kept
for it only and stored counts are never rewritten (Bench saved at 2: this plan 4, the old plan still 2).
Box Jump holds 3 reps with no added weight, Mobility is one 600 sec set. Maxes and logged sets survive a
switch both ways, missing equipment uses the existing swaps, runs never count against the week, an old
backup loads and a new one carries the plan's set counts."""
import sys, os, json, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright

PLAN = {
    'ula-uh': ('Upper Heavy', [('flat-bb-bench', 4, 4, 6), ('bb-row', 4, 5, 8), ('standing-ohp', 3, 5, 8), ('lat-pulldown', 3, 8, 10),
                               ('incline-db-press', 3, 8, 10), ('ez-bar-curl', 2, 10, 12), ('tricep-pushdown', 2, 10, 12)]),
    'ula-lh': ('Lower Heavy', [('bb-squat', 4, 4, 6), ('rdl', 3, 6, 8), ('leg-press', 3, 8, 10), ('standing-calf', 3, 10, 15), ('hanging-leg-raise', 3, 8, 12)]),
    'ula-uv': ('Upper Volume', [('incline-bb-bench', 4, 8, 10), ('pull-up', 3, 6, 10), ('db-bench', 3, 8, 12), ('seated-cable-row', 3, 10, 12),
                                ('seated-ohp', 3, 8, 12), ('db-lat-raise', 3, 12, 15), ('incline-db-curl', 3, 10, 12), ('oh-tricep-ext', 3, 10, 12)]),
    'ula-al': ('Athletic Lower', [('box-jump', 4, 3, 3), ('bulgarian-split-squat', 3, 8, 10), ('sl-db-rdl', 3, 8, 10), ('nordic-curl', 3, 3, 5), ('mobility-10', 1, 600, 600)]),
}
ROWS = "d => buildSession(d, currentTrainWeek).list.map(x => [x.id, setsFor(x.id), x.repRange[0], x.repRange[1]])"
STORE = "JSON.stringify([localStorage.getItem('monk_sessions_v1'), localStorage.getItem('monk_mode_maxes_v1'), localStorage.getItem('monk_setcounts_v1')])"
EXPORT = "(()=>{let out=null;const o=URL.createObjectURL,a=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){};URL.createObjectURL=function(bl){out=bl;return 'blob:x'};exportData();URL.createObjectURL=o;HTMLAnchorElement.prototype.click=a;return out?out.text():null})()"
IMPORT = """(txt)=>{const dt=new DataTransfer();dt.items.add(new File([txt],'b.json'));const i=document.createElement('input');i.type='file';i.files=dt.files;importData(i);}"""
DASH = re.compile(r'[‐-―−-]| - ')
def bench2():  # a saved Bench count of 2, written before the app loads
    return INIT + "if(!localStorage.getItem('rtw_t895')){localStorage.setItem('rtw_t895','1');localStorage.setItem('monk_setcounts_v1',JSON.stringify({'flat-bb-bench':2,'lat-pulldown':3}));}"
def switch(pg, sid): pg.evaluate("confirmChangePlan('%s')" % sid); pg.wait_for_timeout(400); pg.evaluate("document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, init=bench2())
    # The picker offers it beside Upper / Lower; new users still get Upper / Lower.
    pg.evaluate("openChangePlanModal(); changePlanPickDays(4)"); pg.wait_for_timeout(300)
    check('4 days offers Upper Lower Athletic', 'Upper Lower Athletic' in pg.evaluate("document.getElementById('cpStep2Options').innerText"))
    check('new users at 4 days still get Upper / Lower', pg.evaluate("SPLIT_PRESETS_BY_DAYS[4].onboardingDefault") == 'upper-lower' and pg.evaluate("SPLIT_PRESETS_BY_DAYS[4].presets[0]") == 'upper-lower')
    pg.evaluate("closeChangePlanModal()")
    pg.evaluate("userMaxes.bench = 225; userMaxes.squat = 315; userMaxes.ohp = 95; persistMaxes()")
    before = pg.evaluate(STORE)
    check('the old plan shows the saved 2 on Bench', pg.evaluate("activeSplitId") == 'upper-lower' and pg.evaluate("setsFor('flat-bb-bench')") == 2)
    old_range = pg.evaluate("EX_BY_ID['flat-bb-bench'].repRange.join()")
    switch(pg, 'ula')
    check('the plan is active and lifts Mon, Tue, Thu and Fri', pg.evaluate("activeSplit().week") == ['ula-uh', 'ula-lh', 'rest', 'ula-uv', 'ula-al', 'rest', 'rest'])
    for d, (title, want) in PLAN.items():
        check('%s: titled %s' % (d, title), pg.evaluate("SPLIT_DAYS['%s'].title" % d) == title)
        got = pg.evaluate(ROWS, d)
        check('%s: every lift, sets and reps as written' % title, got == [list(x) for x in want], got)
    check('Bench saved at 2 shows 4 on this plan', pg.evaluate("setsFor('flat-bb-bench')") == 4)
    check('the Bench card says Set 1 of 4', (pg.evaluate("tbStart('ula-uh')") or True) and 'Set 1 of 4' in pg.evaluate("document.getElementById('planActive').innerText"))
    check('switching changed no logged set, max or stored set count', pg.evaluate(STORE) == before)
    # A change made on this plan is kept for this plan only.
    pg.evaluate("setExerciseSets('flat-bb-bench', 5); setExerciseSets('lat-pulldown', 2)")
    check('a change on this plan shows here', pg.evaluate("setsFor('flat-bb-bench')") == 5 and pg.evaluate("setsFor('lat-pulldown')") == 2)
    check('it is saved for this plan only, stored counts untouched', pg.evaluate(STORE) == before and json.loads(pg.evaluate("localStorage.getItem('monk_plan_setcounts_v1')")) == {'ula': {'flat-bb-bench': 5, 'lat-pulldown': 2}})
    pg.reload(); pg.wait_for_timeout(1500)
    check('after a reload this plan still shows 5 on Bench', pg.evaluate("activeSplitId") == 'ula' and pg.evaluate("setsFor('flat-bb-bench')") == 5)
    switch(pg, 'upper-lower')
    check('back on the old plan Bench still shows 2', pg.evaluate("setsFor('flat-bb-bench')") == 2 and pg.evaluate("setsFor('lat-pulldown')") == 3)
    check('back on the old plan the library rep range returns', pg.evaluate("EX_BY_ID['flat-bb-bench'].repRange.join()") == old_range == '5,8')
    check('both switches kept every logged set and every max', pg.evaluate(STORE) == before and pg.evaluate("userMaxes.bench") == 225)
    switch(pg, 'ula')
    check('switching back to this plan finds its own count again', pg.evaluate("setsFor('flat-bb-bench')") == 5)
    # Old backup (no planSetCounts) loads; a new one carries them.
    bk = json.loads(pg.evaluate(EXPORT))
    check('a new backup carries the plan and its set counts', bk.get('splitId') == 'ula' and bk.get('planSetCounts') == {'ula': {'flat-bb-bench': 5, 'lat-pulldown': 2}})
    n0 = pg.evaluate("Object.values(sessions).reduce((n,a)=>n+a.length,0)")
    ctx.close()
    ctx, pg, errs2 = page(b, 390, 844, seed=False)
    old = dict(bk); old.pop('planSetCounts'); old['splitId'] = 'upper-lower'
    pg.evaluate(IMPORT, json.dumps(old)); pg.wait_for_timeout(2000); pg.reload(); pg.wait_for_timeout(1500)
    check('an old backup loads every logged set', pg.evaluate("Object.values(sessions).reduce((n,a)=>n+a.length,0)") == n0 and n0 > 0, n0)
    check('an old backup keeps its plan and stored counts', pg.evaluate("activeSplitId") == 'upper-lower' and pg.evaluate("setsFor('flat-bb-bench')") == 2)
    pg.evaluate(IMPORT, json.dumps(bk)); pg.wait_for_timeout(2000); pg.reload(); pg.wait_for_timeout(1500)
    check('a new backup restores the plan and its set counts', pg.evaluate("activeSplitId") == 'ula' and pg.evaluate("setsFor('flat-bb-bench')") == 5)
    errs += errs2; ctx.close()
    # Box Jump holds 3 reps, never weight. Mobility is one 600 sec set and stays there.
    ctx, pg, errs3 = page(b, 390, 844, seed=False)
    switch(pg, 'ula')
    t = pg.evaluate("(()=>{const e=EX_BY_ID['box-jump'];return [logTypeOf(e), effectiveTarget(e,getHistory('box-jump'))]})()")
    check('Box Jump is a bodyweight lift that starts at 3 reps', t[0] == 'bodyweight' and t[1]['reps'] == 3 and not t[1]['weight'] and 'Aim for 3 reps' in t[1]['msg'], t)
    pg.evaluate("""()=>{sessions['box-jump']=[{d:'2026-11-17',week:currentTrainWeek-1,weight:0,reps:3,k:'b',s1:{w:0,r:3,k:'b'},s2:{w:0,r:3,k:'b'},s3:{w:0,r:3,k:'b'},s4:{w:0,r:3,k:'b'}}];
        sessions['mobility-10']=[{d:'2026-11-17',week:currentTrainWeek-1,weight:0,reps:600,k:'t',s1:{w:0,r:600,k:'t',t:600}}];saveSessions();invalidateBuild()}""")
    t = pg.evaluate("effectiveTarget(EX_BY_ID['box-jump'],getHistory('box-jump'))")
    check('Box Jump after 3 reps every set: 3 again, no added weight', t['reps'] == 3 and not t['weight'] and 'weight' not in t['msg'].lower(), t)
    m = pg.evaluate("(()=>{const e=EX_BY_ID['mobility-10'];return [logTypeOf(e), setsFor(e.id), effectiveTarget(e,getHistory(e.id))]})()")
    check('Mobility is one timed set that stays at 600 sec', m[0] == 'timed' and m[1] == 1 and m[2]['reps'] == 600 and '605' not in m[2]['msg'], m)
    # Runs never count against the week: the four lift days alone complete it and keep the streak.
    pg.evaluate("""()=>{splitDayIds().forEach((d,i)=>buildSession(d,currentTrainWeek).list.forEach(x=>{const e={d:['2026-11-16','2026-11-17','2026-11-19','2026-11-20'][i],week:currentTrainWeek,weight:20,reps:5};
        for(let k=1;k<=setsFor(x.id);k++)e['s'+k]={w:20,r:5};(sessions[x.id]=sessions[x.id]||[]).push(e)}));saveSessions();invalidateBuild()}""")
    check('runs on, no runs logged: the four lift days complete the week', pg.evaluate("runningEnabled") and pg.evaluate("findNextUnloggedDay()") is None and pg.evaluate("paPlannedPerWeek()") == 4)
    check('the week counts toward weeks in a row', pg.evaluate("weekStreak()") >= 1)
    errs += errs3; ctx.close()
    # Missing equipment uses the existing swaps.
    ctx, pg, errs4 = page(b, 390, 844, seed=False)
    pg.evaluate("equipAsked=true; equipOwned=equipPresetEquip('dumbbell')")
    switch(pg, 'ula')
    bad = pg.evaluate("splitDayIds().flatMap(d=>programmedDayExercises(d)).filter(e=>!canDoName(activeVariant(e))&&equipKept.indexOf(e.id)===-1).map(e=>e.id)")
    check('Dumbbells only: every lift is swapped to one you can do, or kept and named', bad == [], bad)
    check('Dumbbells only: Bench becomes a dumbbell lift', pg.evaluate("canDoName(activeVariant(EX_BY_ID['flat-bb-bench']))"), pg.evaluate("activeVariant(EX_BY_ID['flat-bb-bench'])"))
    errs += errs4; ctx.close()
    # No dashes in any new app text.
    ctx, pg, errs5 = page(b, 390, 844, seed=False)
    txt = pg.evaluate("""[SPLIT_TEMPLATES.ula.label, SPLIT_TEMPLATES.ula.note].concat(['ula-uh','ula-lh','ula-uv','ula-al'].flatMap(d=>[SPLIT_DAYS[d].title,SPLIT_DAYS[d].focus]),
        ['box-jump','mobility-10'].flatMap(id=>{const e=EX_BY_ID[id];return [e.name,e.note,e.repWhy].concat(e.cues||[],[e.mistake||''])}))""")
    check('no dash in any new plan or lift text', not [x for x in txt if DASH.search(x)], [x for x in txt if DASH.search(x)])
    switch(pg, 'ula')
    for d in ['ula-uh', 'ula-al']:
        pg.evaluate("tbStart('%s')" % d); pg.wait_for_timeout(400)
        #  The minus on the steppers is a button glyph, not text.
        body = '\n'.join(l for l in pg.evaluate("document.getElementById('planActive').innerText").split('\n') if l.strip() not in ('\u2212', '+'))
        check('%s card: no dash, NaN or undefined' % d, not DASH.search(body) and 'NaN' not in body and 'undefined' not in body, body[:200])
    errs += errs5; ctx.close()
    check('no page errors', not errs, errs[:3])
    b.close()
sys.exit(1 if done() else 0)
