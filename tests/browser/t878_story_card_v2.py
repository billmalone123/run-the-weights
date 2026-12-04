"""8.78 story card v2, as a user at 390, in Bold, Clean and Lifts. Hero is the date and the day name with a persimmon
chip: N WINS TODAY (NEW, UP and PR tags), 1 WIN TODAY, or DONE. Every lift up to six, then +N more, each with its top
set and a tag on the right: NEW for a first time, UP N LB when the top set is heavier than last time with reps within 2,
a filled PR for a new max, nothing for a drop or no change, never across a swap. Footer: WEEK X OF Y with one dot per
planned workout and EFFORT n/10 only when effort was logged. Bottom: wordmark, Lift. Run. One plan. and the early access
pill with the brand handle. No pounds moved, URL, dash or exclamation mark on the card. Pounds moved stays on the
roundup. Samples: 3 wins, 0 wins, 1 lift, 5 lifts, rest day with cardio, in ~/Desktop/RTW-queue/share-samples/."""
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
  (o.sets||[]).forEach(([idx,wk,sets,variant])=>{const ex=splitDayExercises('upper-b')[idx];
    const e={d:thu(wk),week:wk,day:'upper-b',variant:variant||activeVariant(ex),failure:null,weight:sets[0][0],reps:sets[0][1]};
    sets.forEach((x,i)=>{e['s'+(i+1)]={w:x[0],r:x[1]}});(s[ex.id]=s[ex.id]||[]).push(e)});
  localStorage.setItem('monk_sessions_v1',JSON.stringify(s));
  localStorage.setItem('monk_mode_train_week_v1','5');
  localStorage.setItem('monk_week_anchor_v1',JSON.stringify({week:5,monday:'2026-11-16'}));
  localStorage.setItem('monk_session_times_v1',JSON.stringify({'2026-11-19|upper-b':{s:Date.now()-40*60000,l:Date.now()-60000}}));
  if(o.effort)localStorage.setItem('monk_feel_v1',JSON.stringify({v:1,m:{'2026-11-19|upper-b':{f:'good',e:o.effort}}}));
  return Object.keys(s).length}"""
REC = r"""window._ft=[];const _f=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t,x,y){if(this.canvas.id==='storyCanvas')window._ft.push([String(t),x,y,String(this.fillStyle).toLowerCase(),this.textAlign,this.font]);return _f.apply(this,arguments)};"""
U, CR, P = [28, 47, 181], [242, 238, 228], [242, 85, 44]
BG = {'bold': U, 'clean': CR, 'lifts': U}
CTA = 'EARLY ACCESS. DM @RUN_THE_WEIGHTS FOR A SPOT.'
def bad(t): return re.search(r'NaN|undefined|Infinity|null|[-‐-―!]', t)
def setup(b, o=None, running=False):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(INIT); pg.add_init_script(REC)
    pg.goto(URL); pg.wait_for_timeout(900)
    if o is not None: pg.evaluate(FX, o); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    return ctx, pg, errs
def tap_done(pg):
    pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(500)
    pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(500)
def paint(pg, st):
    pg.evaluate("window._ft=[]")
    pg.click('#storySheet .story-styles button[data-s="%s"]' % st) if pg.evaluate("RD.style") != st else pg.evaluate("storyPaint()")
    pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    return pg.evaluate("window._ft")
def bands(pg, bg):
    return pg.evaluate("""(bg)=>{const x=storyCanvas.getContext('2d');const near=(d,i,c,t)=>Math.abs(d[i]-c[0])<=t&&Math.abs(d[i+1]-c[1])<=t&&Math.abs(d[i+2]-c[2])<=t;
      const band=(y0,y1)=>{const d=x.getImageData(0,y0,1080,y1-y0).data;for(let i=0;i<d.length;i+=4)if(!near(d,i,bg,2))return false;return true};
      return {top:band(0,250),bot:band(1670,1920)}}""", bg)
SAVED = []
def cards(pg, tag, rows, chip, tags, effort=None, more=0, save=None, title='UPPER B'):
    """rows: expected row names in order (up to 6 shown). tags: {row name: tag text} for rows that get one."""
    check(tag + ': the roundup keeps pounds moved', 'MOVED' in pg.inner_text('#finTitle').upper() or not pg.evaluate("FIN.rd.lifts.length"), pg.inner_text('#finTitle'))
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    check(tag + ': no hook field on the share sheet', not pg.query_selector('#storyHook'))
    for st in ['bold', 'clean', 'lifts']:
        ft = paint(pg, st); txt = [f[0] for f in ft]; up = [t.upper() for t in txt]; px = bands(pg, BG[st])
        S = '%s %s: ' % (tag, st)
        check(S + 'nothing in the top or bottom 250 px', px['top'] and px['bot'], px)
        check(S + 'no dash, exclamation mark, NaN or undefined', not any(bad(t) for t in txt), [t for t in txt if bad(t)])
        check(S + 'no pounds moved, no URL, never the word handle', not any('MOVED' in u or 'VERCEL' in u or 'HTTP' in u or 'HANDLE' in u for u in up), up)
        check(S + 'every drawn text sits inside the safe zone', all(250 < f[2] < 1670 for f in ft), [f[:3] for f in ft if not 250 < f[2] < 1670])
        check(S + 'the day name is the biggest text', title in up and max(ft, key=lambda f: int(re.search(r'(\d+)px', f[5]).group(1)))[0].upper() == title, [(f[0], f[5]) for f in ft][:4])
        di = up.index(pg.evaluate("FIN.rd.date").upper()) if pg.evaluate("FIN.rd.date") else -1
        check(S + 'the date sits small above the day name', di >= 0 and ft[di][2] < ft[up.index(title)][2], ft[:3])
        ci = [i for i, f in enumerate(ft) if f[0].upper() == chip]
        check(S + 'the chip reads %s, ink on persimmon, under the day name' % chip, ci and ft[ci[0]][3] == '#141414' and ft[ci[0]][2] > ft[up.index(title)][2], [f[:4] for f in ft][:5])
        check(S + 'no other chip text', not any(re.match(r'^\d+ WINS? TODAY$|^DONE$', u) for i, u in enumerate(up) if not ci or i != ci[0]))
        shown = rows[:6]
        named = [i for i, u in enumerate(up) if u in [r.upper() for r in shown]]
        check(S + 'every row up to six is drawn, in order', [up[i] for i in named] == [r.upper() for r in shown], ([up[i] for i in named], shown))
        if more: check(S + 'the rest are counted', ('+%d more' % more) in txt, txt)
        else: check(S + 'no more line', not any(t.startswith('+') for t in txt))
        drawn_tags = [u for u in up if re.match(r'^(NEW|PR|UP \d)', u)]
        check(S + 'tags are exactly %s' % sorted(tags.values()), sorted(drawn_tags) == sorted(tags.values()), drawn_tags)
        tf = [f for f in ft if re.match(r'^(NEW|PR|UP \d)', f[0])]
        check(S + 'each tag is on the right', all(f[1] > 540 for f in tf), [f[:3] for f in tf])
        check(S + 'PR is ink on a filled pill, NEW and UP are not', all((f[3] == '#141414') == (f[0] == 'PR') or (f[0] != 'PR' and st == 'clean') for f in tf), [f[:4] for f in tf])
        wk = pg.evaluate("'WEEK '+(FIN.rd.week+1)+' OF '+totalTrainWeeks()")
        check(S + 'footer reads ' + wk, wk in up, up)
        if effort: check(S + 'effort %d/10 is drawn' % effort, ('EFFORT %d/10' % effort) in up, up)
        else: check(S + 'no effort without a logged effort', not any(u.startswith('EFFORT') for u in up), up)
        check(S + 'tagline and early access pill', 'Lift. Run. One plan.' in txt and CTA in txt, txt[-3:])
        check(S + 'no persimmon text', all(f[3] != '#f2552c' for f in ft))
        if save:
            d = pg.evaluate("storyCanvas.toDataURL('image/png')")
            fn = os.path.join(OUT, '%s-%s.png' % (save, st)); open(fn, 'wb').write(base64.b64decode(d.split(',')[1])); SAVED.append(fn)
    pg.click('#storyBack'); pg.wait_for_timeout(200)
    pg.evaluate("RD.style='bold'")
with sync_playwright() as p:
    b = p.chromium.launch()
    def names(pg): return pg.evaluate("splitDayExercises('upper-b').map(e=>activeVariant(e))")
    # ---------- The tag rules on their own ----------
    ctx, pg, errs = setup(b, {})
    T = pg.evaluate("""()=>{const t=(cur,prior)=>{const pv=prior.length?{d:'2026-11-12',sets:prior[prior.length-1],all:Object.fromEntries(prior.map((s,i)=>['2026-11-0'+(i+1),s]))}:null;
      const tg=storyTag(pv,rdBest(cur),pv?rdBest(pv.sets):null);return tg?tg.t:''};
      return {
        first:t([{w:100,r:5}],[]),
        pr:t([{w:140,r:5}],[[{w:135,r:5}]]),
        prFewerReps:t([{w:140,r:2}],[[{w:135,r:8}]]),
        up:t([{w:110,r:8}],[[{w:120,r:8}],[{w:100,r:8}]]),
        upTwoFewer:t([{w:110,r:6}],[[{w:120,r:8}],[{w:100,r:8}]]),
        upThreeFewer:t([{w:110,r:5}],[[{w:120,r:8}],[{w:100,r:8}]]),
        upThreeMore:t([{w:110,r:11}],[[{w:120,r:8}],[{w:100,r:8}]]),
        same:t([{w:100,r:8}],[[{w:100,r:8}]]),
        moreRepsSameWeight:t([{w:100,r:10}],[[{w:100,r:8}]]),
        drop:t([{w:95,r:8}],[[{w:100,r:8}]]),
        bwPR:t([{w:0,r:15,k:'b'}],[[{w:0,r:12,k:'b'}]]),
        bwSame:t([{w:0,r:12,k:'b'}],[[{w:0,r:12,k:'b'}]]),
        bwLoadUp:t([{w:25,r:8,k:'b'}],[[{w:45,r:5,k:'b'}],[{w:20,r:8,k:'b'}]]),
        timedPR:t([{w:0,r:75,k:'t'}],[[{w:0,r:60,k:'t'}]]),
        kindChange:t([{w:100,r:8}],[[{w:0,r:12,k:'b'}]]),
        bwTxt:rdSetTxt({w:0,r:12,k:'b'}), timedTxt:rdSetTxt({w:0,r:45,k:'t'}), wTxt:rdSetTxt({w:185,r:5})}}""")
    exp = {'first': 'NEW', 'pr': 'PR', 'prFewerReps': 'PR', 'up': 'UP 10 LB', 'upTwoFewer': 'UP 10 LB', 'upThreeFewer': '', 'upThreeMore': '',
           'same': '', 'moreRepsSameWeight': '', 'drop': '', 'bwPR': 'PR', 'bwSame': '', 'bwLoadUp': 'UP 5 LB', 'timedPR': 'PR', 'kindChange': '',
           'bwTxt': 'BW x 12', 'timedTxt': '45 sec', 'wTxt': '185 x 5'}
    for k, v in exp.items(): check('rule %s gives %r' % (k, v), T[k] == v, T[k])
    ctx.close()
    # ---------- Three wins: PR, UP, NEW, and a drop with no tag. Effort 7 ----------
    ctx, pg, errs = setup(b, {'effort': 7, 'sets': [
        [0, 4, [[135, 5]]], [0, 5, [[145, 5], [140, 5]]],
        [1, 3, [[120, 8]]], [1, 4, [[100, 8]]], [1, 5, [[110, 8], [110, 7]]],
        [2, 5, [[40, 10]]],
        [3, 4, [[100, 8]]], [3, 5, [[95, 8]]]]})
    tap_done(pg); n = names(pg)
    cards(pg, 'three wins', n[:4], '3 WINS TODAY', {n[0]: 'PR', n[1]: 'UP 10 LB', n[2]: 'NEW'}, effort=7, save='3-wins')
    check('three wins: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- Zero wins: same, same weight fewer reps, a drop ----------
    ctx, pg, errs = setup(b, {'sets': [
        [0, 4, [[135, 5]]], [0, 5, [[135, 5]]],
        [1, 4, [[100, 8]]], [1, 5, [[100, 6]]],
        [2, 4, [[50, 10]]], [2, 5, [[45, 10]]]]})
    tap_done(pg); n = names(pg)
    cards(pg, 'zero wins', n[:3], 'DONE', {}, save='0-wins')
    check('zero wins: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- One lift, first time ----------
    ctx, pg, errs = setup(b, {'sets': [[0, 5, [[135, 5], [135, 5]]]]})
    tap_done(pg); n = names(pg)
    cards(pg, 'one lift', n[:1], '1 WIN TODAY', {n[0]: 'NEW'}, save='1-lift')
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    pg.evaluate("IG_HANDLE=''"); ft = paint(pg, 'bold')
    check('an empty handle hides the early access pill', not any('EARLY ACCESS' in f[0] for f in ft) and 'Lift. Run. One plan.' in [f[0] for f in ft], [f[0] for f in ft][-3:])
    pg.click('#storyBack'); pg.wait_for_timeout(200)
    check('one lift: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- Five lifts: PR, heavier but reps 5 off (no tag), a swap (NEW, never compared), UP within 2, a drop. Effort 9 ----------
    ctx, pg, errs = setup(b, {'effort': 9, 'sets': [
        [0, 4, [[135, 5]]], [0, 5, [[150, 4]]],
        [1, 3, [[130, 8]]], [1, 4, [[100, 4]]], [1, 5, [[110, 9]]],
        [2, 4, [[60, 8]], 'Seated Dumbbell Press'], [2, 5, [[40, 8]]],
        [3, 3, [[130, 8]]], [3, 4, [[100, 8]]], [3, 5, [[105, 10]]],
        [4, 4, [[60, 12]]], [4, 5, [[55, 12]]]]})
    tap_done(pg); n = names(pg)
    check('five lifts: the swapped lift is compared only with itself', pg.evaluate("FIN.rd.lifts[2].first"), pg.evaluate("FIN.rd.lifts[2].prev"))
    cards(pg, 'five lifts', n[:5], '3 WINS TODAY', {n[0]: 'PR', n[2]: 'NEW', n[3]: 'UP 5 LB'}, effort=9, save='5-lifts')
    check('five lifts: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- Seven lifts: six rows then +1 more ----------
    ctx, pg, errs = setup(b, {'sets': [[i, 5, [[50 + 5 * i, 8]]] for i in range(7)]})
    tap_done(pg); n = names(pg)
    cards(pg, 'seven lifts', n, '7 WINS TODAY', {x: 'NEW' for x in n[:6]}, more=1)
    check('seven lifts: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- Rest day with cardio, on the default split where today is a rest day ----------
    ctx, pg, errs = setup(b)
    check('today is a rest day', pg.evaluate("activeSplit().week[3]") == 'rest')
    pg.evaluate("goTab('today')"); pg.wait_for_timeout(400)
    pg.click('#todayRest .rest-log-cardio'); pg.wait_for_timeout(200)
    pg.click('#cdActs button:has-text("Row")'); pg.fill('#cdMin', '20'); pg.select_option('#cdEff', '6')
    pg.click('#cdSave'); pg.wait_for_timeout(300)
    pg.click('#todayRest .rest-roundup'); pg.wait_for_timeout(500)
    check('rest day: one ring for the logged rest day', pg.evaluate("storyWeek(FIN.rd).rest") == 1, pg.evaluate("storyWeek(FIN.rd)"))
    cards(pg, 'rest day cardio', ['Row'], 'DONE', {}, effort=6, save='rest-day-cardio', title=pg.evaluate("FIN.rd.title").upper())
    check('rest day: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
print('Samples:'); [print(' ', f) for f in SAVED]
sys.exit(1 if done() else 0)
