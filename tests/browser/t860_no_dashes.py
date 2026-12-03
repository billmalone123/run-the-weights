"""8.60: no dashes in lift names or app text, as a user at 390. Built in and library names lost their hyphens
(Single Arm Cable Row, T Bar Row, Weighted Sit Up); ids did not change. Old logs, a kept swap, a favorite and a
hidden lift saved with the old spelling still load and show the new name, and last time still finds the old log.
A custom exercise keeps its own dash. Search finds a lift typed either way. The swap list, the plan list, the lift
cards, the roundup and the story canvas text carry no dash and no exclamation mark."""
import sys, os, json, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
OLD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ids_143.json')))
DASH = re.compile(r'[‐-―!]|\w-\w|\s-\s|\s-$|^-\s')
def bad(t): return sorted({m for m in re.findall(r'.{0,24}(?:[‐-―!]|\w-\w|\s-\s).{0,24}', t)})[:4]
#  Thursday Nov 19 2026 is upper-b, plan week 6 (index 5). Old logs on earlier Thursdays, saved with the old spelling.
FX = r"""()=>{
  setSplit('upper-lower');
  const dk=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
  const thu=w=>dk(new Date(2026,10,19+7*(w-5)));
  const e=(wk,v,w,r)=>({d:thu(wk),week:wk,day:'upper-b',variant:v,failure:null,weight:w,reps:r,s1:{w:w,r:r},s2:{w:w,r:r}});
  const s={'sa-cable-row':[e(3,'Single-Arm Cable Row',60,12),e(4,'Single-Arm Cable Row',65,12),e(5,'Single Arm Cable Row',70,12)],
           'machine-row':[e(4,'Single-Arm Dumbbell Row',70,10),e(5,'Single Arm Dumbbell Row',75,10)]};
  localStorage.setItem('monk_sessions_v1',JSON.stringify(s));
  localStorage.setItem('monk_mode_train_week_v1','5');
  localStorage.setItem('monk_week_anchor_v1',JSON.stringify({week:5,monday:'2026-11-16'}));
  localStorage.setItem(VARIANTS_KEY,JSON.stringify({'machine-row':'Single-Arm Dumbbell Row'}));
  localStorage.setItem(FAV_EX_KEY,JSON.stringify(['T-Bar Row']));
  localStorage.setItem(HIDDEN_EX_KEY,JSON.stringify(['Close-Grip Bench Press']));
  localStorage.setItem('monk_swap_usage_v1',JSON.stringify({v:1,n:{'Single-Arm Dumbbell Row':6}}));
  return 1}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(INIT)
    pg.add_init_script("""(()=>{const f=CanvasRenderingContext2D.prototype.fillText;window._ft=[];
      CanvasRenderingContext2D.prototype.fillText=function(t){window._ft.push(String(t));return f.apply(this,arguments)}})()""")
    pg.goto(URL); pg.wait_for_timeout(900)
    pg.evaluate(FX); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    # ---- The catalog.
    d = pg.evaluate("""(()=>{const out=[];EXERCISES.filter(e=>!e.custom).forEach(e=>{['name','repWhy','note','rest','time','mistake','cue'].forEach(f=>{if(typeof e[f]==='string')out.push(e[f])});(e.cues||[]).forEach(c=>out.push(c))});
      Object.values(EX_CUES).forEach(c=>out.push(c));Object.values(EX_ALTS).forEach(l=>l.forEach(n=>out.push(n)));return out})()""")
    check('no built in or library name, cue, mistake, note or rep reason has a dash or "!"', not [t for t in d if DASH.search(t)], [t[:60] for t in d if DASH.search(t)][:4])
    have = pg.evaluate("Object.fromEntries(EXERCISES.map(e=>[e.id,e.name]))")
    check('the 143 ids from before are all still there', all(i in have for i, n in OLD), [i for i, n in OLD if i not in have][:3])
    check('renamed lifts keep their ids', [have.get(i) for i in ['sa-cable-row', 'low-high-fly', 'weighted-situp']] == ['Single Arm Cable Row', 'Low to High Cable Fly', 'Weighted Sit Up'])
    check('library lifts were already plain: Push Up, Pull Up, Dumbbell Step Up', all(n in have.values() for n in ['Push Up', 'Pull Up', 'Dumbbell Step Up']))
    check('the swap names lost their dashes: T Bar Row, Single Arm Dumbbell Row', pg.evaluate("EX_ALTS['chest-supp-row'].includes('T Bar Row')&&EX_ALTS['machine-row'].includes('Single Arm Dumbbell Row')"))
    check('equipment still reads from the name: T Bar Row is barbell, Step Ups bodyweight, Pull Ups pull up bar',
          pg.evaluate("[equipmentOf('T Bar Row'),equipmentOf('Step Ups'),equipmentOf('Pull Ups'),equipmentOf('Band Pull Aparts'),equipmentOf('T-Bar Row')]") == ['barbell', 'bodyweight', 'pullup-bar', 'band', 'barbell'])
    # ---- Old data with the old spelling.
    check('a kept swap saved as Single-Arm Dumbbell Row shows as Single Arm Dumbbell Row', pg.evaluate("activeVariant(EX_BY_ID['machine-row'])") == 'Single Arm Dumbbell Row')
    check('the stored swap is not rewritten on load', json.loads(pg.evaluate("localStorage.getItem(VARIANTS_KEY)")) == {'machine-row': 'Single-Arm Dumbbell Row'})
    check('a favorite saved as T-Bar Row is still a favorite', pg.evaluate("isFavName('T Bar Row')"))
    check('a lift hidden as Close-Grip Bench Press stays hidden', pg.evaluate("isHiddenName('Close Grip Bench Press')"))
    check('old swap counts follow the new name', pg.evaluate("loadSwapUsage()['Single Arm Dumbbell Row']") == 6)
    check('last time finds the old Single-Arm Cable Row log', (pg.evaluate("(prevWeekEntry(sessions['sa-cable-row'],5,EX_BY_ID['sa-cable-row'])||{}).weight") == 65))
    check('last time finds the old Single-Arm Dumbbell Row log for the swapped slot', (pg.evaluate("(prevWeekEntry(sessions['machine-row'],5,EX_BY_ID['machine-row'])||{}).weight") == 70))
    check('history reads the old entry as the new name', pg.evaluate("entryVariant(sessions['sa-cable-row'][0],EX_BY_ID['sa-cable-row'])") == 'Single Arm Cable Row')
    # ---- Progress shows the old logs under the new name.
    go(pg, 'calendar'); pg.evaluate("_progView='lifts';setProgEx('sa-cable-row')"); pg.wait_for_timeout(500)
    pt = pg.inner_text('#tab-calendar') if pg.query_selector('#tab-calendar') else pg.inner_text('body')
    check('Progress shows the old Single-Arm Cable Row logs as Single Arm Cable Row', 'Single Arm Cable Row' in pt and 'Single-Arm' not in pt and '65' in pt, pt[:200])
    # ---- Train tab, the plan list for the day.
    go(pg, 'training'); pg.evaluate("switchDay&&switchDay('upper-b')"); pg.wait_for_timeout(500)
    t = pg.inner_text('#tab-training') if pg.query_selector('#tab-training') else pg.inner_text('body')
    check('the day list shows Single Arm Cable Row and Single Arm Dumbbell Row', 'Single Arm Cable Row' in t and 'Single Arm Dumbbell Row' in t, t[:200])
    check('the plan list and lift cards carry no dash or "!"', not DASH.search(t), bad(t))
    labels = pg.evaluate("[...document.querySelectorAll('#tab-training [aria-label]')].map(e=>e.getAttribute('aria-label'))")
    check('no dash in the screen reader labels either', not [l for l in labels if DASH.search(l)], [l for l in labels if DASH.search(l)][:3])
    # ---- Swap list.
    for eid in ['machine-row', 'sa-cable-row', 'chest-supp-row', 'weighted-situp']:
        pg.evaluate("openSwapSheet('%s')" % eid); pg.wait_for_timeout(300)
        st = pg.inner_text('#swapSheet')
        check('swap list for %s: no dash or "!"' % eid, st and not DASH.search(st), bad(st))
        pg.evaluate("closeSwapSheet()"); pg.wait_for_timeout(200)
    o = pg.evaluate("swapOptions(EX_BY_ID['chest-supp-row'])")
    check('T Bar Row is in the row swap list once', (o['curated'] + o['more']).count('T Bar Row') == 1 and not [n for n in o['curated'] + o['more'] if 'T-Bar' in n], o['curated'])
    # ---- Search, both spellings.
    for q, want in [('single-arm cable', 'Single Arm Cable Row'), ('single arm cable', 'Single Arm Cable Row'), ('Single-Arm', 'Single Arm Cable Row'),
                    ('sit-up', 'Weighted Sit Up'), ('sit up', 'Weighted Sit Up'), ('pull-up', 'Pull Up'), ('pull up', 'Pull Up'), ('low-to-high', 'Low to High Cable Fly')]:
        r = pg.evaluate("exerciseSearch(%s,40).map(e=>e.name)" % json.dumps(q))
        check('search "%s" finds %s' % (q, want), want in r, r[:5])
    go(pg, 'quicklog'); pg.click('#qlOldBtn'); pg.click('#quicklogPicker button'); pg.wait_for_timeout(200)
    for q in ['single-arm cable', 'single arm cable']:
        pg.fill('#exSheetQ', q); pg.wait_for_timeout(250)
        st = pg.inner_text('#exSheetList')
        check('the add sheet finds Single Arm Cable Row for "%s"' % q, 'Single Arm Cable Row' in st, st[:120])
    pg.evaluate("closeExSheet&&closeExSheet()") if pg.evaluate("typeof closeExSheet") == 'function' else None
    pg.evaluate("openSwapSheet('chest-supp-row')"); pg.wait_for_timeout(300)
    for q in ['t-bar', 't bar']:
        if pg.query_selector('#swapSheet input[type="text"], #swapSheet input[type="search"]'):
            pg.fill('#swapSheet input[type="text"], #swapSheet input[type="search"]', q); pg.wait_for_timeout(250)
            st = pg.inner_text('#swapSheet')
            check('the swap search finds T Bar Row for "%s"' % q, 'T Bar Row' in st, st[:160])
    pg.evaluate("closeSwapSheet()"); pg.wait_for_timeout(200)
    # ---- A custom exercise keeps its dash.
    cid = pg.evaluate("(cxRemember('My-Row Thing','back','weighted')||{}).id")
    check('a custom exercise keeps the name it was given', pg.evaluate("(EX_BY_ID[%s]||{}).name" % json.dumps(cid)) == 'My-Row Thing' and pg.evaluate("canonName('My-Row Thing')") == 'My-Row Thing')
    # ---- Roundup and story.
    go(pg, 'training'); pg.evaluate("switchDay&&switchDay('upper-b')"); pg.wait_for_timeout(300)
    pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(500)
    pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(600)
    rt = pg.evaluate("finSheet.innerText")
    check('the roundup opens and names the lift without a dash', 'Single Arm' in rt, rt[:200])
    check('the roundup has no dash or "!"', not DASH.search(rt), bad(rt))
    pg.evaluate("window._ft=[]")
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    for stl in ['bold', 'clean', 'lifts']:
        pg.click('#storySheet .story-styles button[data-s="%s"]' % stl); pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    ft = pg.evaluate("window._ft")
    check('the story canvas drew text', len(ft) > 10, len(ft))
    check('the story canvas names the lift without a dash', any('SINGLE ARM' in x.upper() for x in ft), ft[:12])
    check('no story canvas text has a dash or "!"', not [x for x in ft if DASH.search(x)], [x for x in ft if DASH.search(x)][:4])
    st = pg.inner_text('#storySheet')
    check('the story sheet text has no dash or "!"', not DASH.search(st), bad(st))
    check('no page errors', not errs, errs[:2])
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
