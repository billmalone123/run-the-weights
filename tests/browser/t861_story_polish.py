"""8.61 story image polish, as a user at 390. Days with one, four and six lifts and a PR day with a streak, each in
Bold, Clean and Lifts. The card fills the safe zone (no more than 15 percent of it blank above the logo), nothing is in
the top or bottom 250 px, Bold shows up to four lifts with best set and change and a persimmon bar, Lifts is
ultramarine with one row per lift and the change on a persimmon pill, ink text only on Clean and on persimmon fills,
a hook line the user can edit, workouts this week and a streak. Samples go to ~/Desktop/RTW-queue/share-samples/."""
import sys, os, re, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
OUT = os.path.expanduser('~/Desktop/RTW-queue/share-samples')
os.makedirs(OUT, exist_ok=True)
#  Thursday Nov 19 2026 is upper-b, plan week 6 (index 5). Earlier weeks fall on Thursdays before it.
FX = r"""(o)=>{
  setSplit('upper-lower');
  const dk=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
  const thu=w=>dk(new Date(2026,10,19+7*(w-5))), s={};
  const put=(id,e)=>{(s[id]=s[id]||[]).push(e)};
  const add=(idx,wk,sets)=>{const ex=splitDayExercises('upper-b')[idx];
    const e={d:thu(wk),week:wk,day:'upper-b',variant:activeVariant(ex),failure:null,weight:sets[0][0],reps:sets[0][1]};
    sets.forEach((x,i)=>{e['s'+(i+1)]={w:x[0],r:x[1]}});put(ex.id,e)};
  (o.sets||[]).forEach(x=>add(x[0],x[1],x[2]));
  //  Every planned day done in the weeks given, for a streak, plus earlier days this week.
  const days=['upper-a','lower-a','upper-b','lower-b'];
  const one=(day,d,wk)=>{const ex=splitDayExercises(day)[0];put(ex.id,{d:d,week:wk,day:day,variant:activeVariant(ex),failure:null,weight:100,reps:5,s1:{w:100,r:5}})};
  (o.full||[]).forEach(wk=>{const mon=new Date(2026,10,16+7*(wk-5));[0,1,3,4].forEach((off,i)=>one(days[i],dk(new Date(mon.getFullYear(),mon.getMonth(),mon.getDate()+off)),wk))});
  if(o.thisWeek){one('upper-a','2026-11-16',5);one('lower-a','2026-11-17',5)}
  localStorage.setItem('monk_sessions_v1',JSON.stringify(s));
  localStorage.setItem('monk_mode_train_week_v1','5');
  localStorage.setItem('monk_week_anchor_v1',JSON.stringify({week:5,monday:'2026-11-16'}));
  localStorage.setItem('monk_session_times_v1',JSON.stringify({'2026-11-19|upper-b':{s:Date.now()-40*60000,l:Date.now()-60000}}));
  return Object.keys(s).length}"""
REC = r"""window._ft=[];const _f=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t,x,y){if(this.canvas.id==='storyCanvas')window._ft.push([String(t),x,y,String(this.fillStyle).toLowerCase(),this.textAlign,this.font]);return _f.apply(this,arguments)};"""
def setup(b, o):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', accept_downloads=True); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(INIT); pg.add_init_script(REC)
    pg.goto(URL); pg.wait_for_timeout(900)
    pg.evaluate(FX, o); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    return ctx, pg, errs
def tap_done(pg):
    pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(500)
    pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(500)
U, CR, P, INK = [28, 47, 181], [242, 238, 228], [242, 85, 44], [20, 20, 20]
BG = {'bold': U, 'clean': CR, 'lifts': U}
LOGO_TOP = 1920 - 250 - 60 - 72
def paint(pg, st):
    pg.evaluate("window._ft=[]")
    pg.click('#storySheet .story-styles button[data-s="%s"]' % st) if pg.evaluate("RD.style") != st else pg.evaluate("storyPaint()")
    pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    return pg.evaluate("window._ft")
def pixels(pg, bg):
    return pg.evaluate("""([bg,P])=>{const x=storyCanvas.getContext('2d');const near=(d,i,c,t)=>Math.abs(d[i]-c[0])<=t&&Math.abs(d[i+1]-c[1])<=t&&Math.abs(d[i+2]-c[2])<=t;
      const band=(y0,y1)=>{const d=x.getImageData(0,y0,1080,y1-y0).data;for(let i=0;i<d.length;i+=4)if(!near(d,i,bg,2))return false;return true};
      const d=x.getImageData(0,250,1080,1420).data;let p=0,lo=1670,hi=250;for(let i=0;i<d.length;i+=4){if(near(d,i,P,6))p++;if(!near(d,i,bg,40)){const y=250+Math.floor(i/4/1080);if(y<lo)lo=y;if(y>hi)hi=y}}
      return {top:band(0,250),bot:band(1670,1920),persimmon:p,first:lo,last:hi}}""", [bg, P])
def bad(t): return re.search(r'NaN|undefined|Infinity|null|[-‐-―!]', t)
SAVED = []
def cards(pg, tag, names, save=True, expect_wk=None, expect_streak=None):
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    hooks = pg.evaluate("STORY_HOOKS")
    hook0 = pg.input_value('#storyHook')
    check(tag + ': the hook line starts from the plain set', hook0 in hooks and not bad(hook0), hook0)
    check(tag + ': the hook field and Another line are 44 px or more', pg.evaluate("['storyHook','storyHookNext'].every(i=>document.getElementById(i).getBoundingClientRect().height>=44)"))
    for st in ['bold', 'clean', 'lifts']:
        ft = paint(pg, st); px = pixels(pg, BG[st]); txt = [f[0] for f in ft]; up = [t.upper() for t in txt]
        check('%s %s: nothing in the top or bottom 250 px' % (tag, st), px['top'] and px['bot'], px)
        body = [f for f in ft if f[0] != hook0 and f[0] != 'runtheweights.vercel.app']
        last = max(f[2] for f in body)
        check('%s %s: no more than 15 percent of the safe zone blank above the logo' % (tag, st), LOGO_TOP - last <= 0.15 * 1420, LOGO_TOP - last)
        check('%s %s: the content starts near the top safe line' % (tag, st), px['first'] - 250 <= 0.15 * 1420, px['first'])
        check('%s %s: the hook line sits above the logo' % (tag, st), any(f[0] == hook0 and last < f[2] < LOGO_TOP for f in ft), [f for f in ft if f[0] == hook0])
        check('%s %s: no dash, exclamation mark, NaN or undefined in any text' % (tag, st), not any(bad(t) for t in txt if t != 'runtheweights.vercel.app'), [t for t in txt if bad(t)])
        shown = names[:6] if st == 'lifts' else names[:4]
        check('%s %s: every lift up to %d is drawn' % (tag, st, len(shown)), all(any(n.upper() in u for u in up) for n in shown), (shown, txt))
        if len(names) > len(shown): check('%s %s: the rest are counted' % (tag, st), ('%d more lift' % (len(names) - len(shown))) in ' '.join(txt), txt)
        cols = set(f[3] for f in ft if f[0] not in ('PR',) and not re.match(r'^(UP |DOWN |SAME |FIRST )', f[0]))
        if st == 'clean': check('clean %s: text is ink or ultramarine only' % tag, cols <= {'#141414', '#1c2fb5'}, cols)
        else: check('%s %s: text is cream, ink only on persimmon fills' % (tag, st), cols == {'#f2eee4'}, cols)
        check('%s %s: no persimmon text' % (tag, st), all(f[3] != '#f2552c' for f in ft))
        if expect_wk: check('%s %s: workouts this week' % (tag, st), expect_wk.upper() in up, up)
        if expect_streak: check('%s %s: streak in weeks' % (tag, st), expect_streak.upper() in up, up)
        elif expect_streak is False: check('%s %s: no streak without the data' % (tag, st), not any('IN A ROW' in u for u in up))
        if st == 'bold':
            check('bold %s: the persimmon accent bar is drawn' % tag, px['persimmon'] >= 170 * 14 * 0.8, px['persimmon'])
            rows = [f for f in ft if f[4] == 'right' and f[0] != 'runtheweights.vercel.app']
            check('bold %s: each lift with a change has it on the right' % tag, len(rows) == min(4, len(names)), [r[0] for r in rows])
        if st == 'lifts':
            check('lifts %s: ultramarine background' % tag, px['top'])
            sets = [f for f in ft if f[4] == 'right' and f[0] != 'runtheweights.vercel.app']
            check('lifts %s: one row per lift with the set on the right' % tag, len(sets) == len(shown) and all(re.search(r' x |BW|sec', s[0]) for s in sets), [s[0] for s in sets])
            pills = [f for f in ft if re.match(r'^(UP |DOWN |SAME |FIRST )', f[0])]
            check('lifts %s: each change is ink on a persimmon pill' % tag, pills and all(f[3] == '#141414' for f in pills) and px['persimmon'] > 2000, (pills, px['persimmon']))
        if save:
            d = pg.evaluate("storyCanvas.toDataURL('image/png')")
            fn = os.path.join(OUT, '%s-%s.png' % (tag, st)); open(fn, 'wb').write(base64.b64decode(d.split(',')[1])); SAVED.append(fn)
    # The hook can be changed, swapped and cleared before sharing.
    pg.fill('#storyHook', 'My own words'); pg.wait_for_timeout(300); pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    check(tag + ': an edited hook is drawn on the image', 'My own words' in pg.evaluate("window._ft.map(f=>f[0])"))
    pg.evaluate("window._shared=null;navigator.canShare=f=>!!(f&&f.files);navigator.share=o=>{window._shared=o.files.map(f=>[f.name,f.size]);return Promise.resolve()};0")
    same = pg.evaluate("new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result===storyCanvas.toDataURL('image/png'));f.readAsDataURL(RD.blob)})")
    check(tag + ': the shared file is the edited preview', same)
    pg.click('#storyHookNext'); pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    check(tag + ': Another line picks one from the set', pg.input_value('#storyHook') in hooks)
    pg.fill('#storyHook', ''); pg.wait_for_timeout(300); pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    pg.evaluate("window._ft=[]"); pg.evaluate("storyPaint()"); pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    check(tag + ': a blank hook draws no hook', not any(t in hooks for t in pg.evaluate("window._ft.map(f=>f[0])")))
    pg.click('#storyBack'); pg.wait_for_timeout(200)
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    check(tag + ': the edit is kept for the same workout', pg.input_value('#storyHook') == '')
    pg.click('#storyBack'); pg.wait_for_timeout(200)
    pg.evaluate("RD.style='bold'")
with sync_playwright() as p:
    b = p.chromium.launch()
    def names_of(pg, n): return pg.evaluate("n=>splitDayExercises('upper-b').slice(0,n).map(e=>activeVariant(e))", n)
    # ---------- One lift, first time ----------
    ctx, pg, errs = setup(b, {'sets': [[0, 5, [[135, 5], [135, 5]]]]})
    tap_done(pg); cards(pg, 'one-lift', names_of(pg, 1), expect_streak=False)
    check('one lift: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- Four lifts with history, two earlier days this week ----------
    sets = []
    for i in range(4): sets += [[i, 4, [[100 + 20 * i, 8], [100 + 20 * i, 8]]], [i, 5, [[105 + 20 * i, 8], [105 + 20 * i, 7]]]]
    ctx, pg, errs = setup(b, {'sets': sets, 'thisWeek': 1})
    tap_done(pg); wk = pg.evaluate("FIN.rd.wk")
    check('four lifts: workouts this week reads n of 4', bool(wk) and re.match(r'^\d of 4 workouts this week$', wk), wk)
    cards(pg, 'four-lifts', names_of(pg, 4), expect_wk=wk)
    check('four lifts: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- Six lifts, a PR, a streak ----------
    sets = []
    for i in range(6): sets += [[i, 4, [[100 + 15 * i, 8]]], [i, 5, [[100 + 15 * i + (10 if i == 0 else 0), 8], [100 + 15 * i, 9]]]]
    ctx, pg, errs = setup(b, {'sets': sets, 'full': [3, 4], 'thisWeek': 1})
    tap_done(pg); sk = pg.evaluate("FIN.rd.streak")
    check('six lifts: a streak shows when every planned workout was done in the weeks before', sk == '%d weeks in a row' % pg.evaluate("weekStreak()") and bool(sk) and sk.endswith('weeks in a row'), [sk, pg.evaluate("weekStreak()")])
    cards(pg, 'six-lifts', names_of(pg, 6), expect_wk=pg.evaluate("FIN.rd.wk"), expect_streak=sk)
    check('six lifts: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
print('Samples:'); [print(' ', f) for f in SAVED]
sys.exit(1 if done() else 0)
