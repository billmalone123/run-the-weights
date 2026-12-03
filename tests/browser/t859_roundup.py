"""8.59 roundup after DONE and the story image, as a user at 390. Five days: a normal day with a previous session,
a first ever log, a bodyweight heavy day, a run, a PR day. DONE still finishes when the roundup throws. The image is
1080 by 1920 with nothing in the top or bottom 250 px, the preview is the export, all three styles, See your progress
and back, Back, Reopen, Undo. Sample PNGs go to ~/Desktop/RTW-queue/share-samples/."""
import sys, os, json, re, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
OUT = os.path.expanduser('~/Desktop/RTW-queue/share-samples')
os.makedirs(OUT, exist_ok=True)
#  Thursday Nov 19 2026 is upper-b, plan week 6 (index 5). Earlier weeks fall on Thursdays before it.
FX = r"""(o)=>{
  setSplit('upper-lower');
  const dk=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
  const thu=w=>dk(new Date(2026,10,19+7*(w-5))), s={};
  const add=(idx,wk,sets,k)=>{const ex=splitDayExercises('upper-b')[idx];
    const e={d:thu(wk),week:wk,day:'upper-b',variant:activeVariant(ex),failure:null,weight:k?0:sets[0][0],reps:sets[0][1]};
    sets.forEach((x,i)=>{e['s'+(i+1)]=k?{w:x[0],r:x[1],k:k}:{w:x[0],r:x[1]}});if(k)e.k=k;(s[ex.id]=s[ex.id]||[]).push(e)};
  (o.sets||[]).forEach(x=>add(x[0],x[1],x[2],x[3]));
  localStorage.setItem('monk_sessions_v1',JSON.stringify(s));
  localStorage.setItem('monk_mode_train_week_v1','5');
  localStorage.setItem('monk_week_anchor_v1',JSON.stringify({week:5,monday:'2026-11-16'}));
  localStorage.setItem('monk_session_times_v1',JSON.stringify({'2026-11-19|upper-b':{s:Date.now()-40*60000,l:Date.now()-60000}}));
  if(o.run) localStorage.setItem('monk_run_logs_v1',JSON.stringify(o.run));
  return Object.keys(s).length}"""
def setup(b, o):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', accept_downloads=True); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(INIT)
    pg.goto(URL); pg.wait_for_timeout(900)
    pg.evaluate(FX, o); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    return ctx, pg, errs
def tap_done(pg):
    pg.evaluate("tbStart('upper-b')"); pg.wait_for_timeout(500)
    pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(500)
def rtext(pg): return pg.evaluate("finSheet.innerText")
def clean(t): return not re.search(r'NaN|undefined|Infinity|null|[–—!]| - ', t)
BG = {'bold': [28, 47, 181], 'clean': [242, 238, 228], 'lifts': [28, 47, 181]}
def story(pg, tag):
    """Open Share to Story, check every style, save the samples. Returns to the roundup."""
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    check(tag + ': Share to Story opens with Bold first', pg.evaluate("RD.style") == 'bold' and pg.is_visible('#storyCanvas'))
    for st in ['bold', 'clean', 'lifts']:
        pg.click('#storySheet .story-styles button[data-s="%s"]' % st); pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
        g = pg.evaluate("""(bg)=>{const c=storyCanvas,x=c.getContext('2d');const band=(y0,y1)=>{const d=x.getImageData(0,y0,1080,y1-y0).data;for(let i=0;i<d.length;i+=4)if(Math.abs(d[i]-bg[0])>2||Math.abs(d[i+1]-bg[1])>2||Math.abs(d[i+2]-bg[2])>2)return false;return true};
          const mid=x.getImageData(0,250,1080,1420).data;let ink=0;for(let i=0;i<mid.length;i+=4)if(Math.abs(mid[i]-bg[0])>40)ink++;
          return [c.width,c.height,band(0,250),band(1670,1920),ink]}""", BG[st])
        check('%s %s: 1080 by 1920' % (tag, st), g[:2] == [1080, 1920], g)
        check('%s %s: nothing in the top 250 or bottom 250 px' % (tag, st), g[2] and g[3], g)
        check('%s %s: the safe zone has the card on it' % (tag, st), g[4] > 20000, g[4])
        same = pg.evaluate("new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result===storyCanvas.toDataURL('image/png'));f.readAsDataURL(RD.blob)})")
        check('%s %s: the preview is the image that is shared' % (tag, st), same)
        d = pg.evaluate("storyCanvas.toDataURL('image/png')")
        fn = os.path.join(OUT, '%s-%s.png' % (tag, st)); open(fn, 'wb').write(base64.b64decode(d.split(',')[1])); SAVED.append(fn)
    pg.evaluate("window._shared=null;navigator.canShare=f=>!!(f&&f.files);navigator.share=o=>{window._shared=o.files.map(f=>[f.name,f.type,f.size]);return Promise.resolve()};0")
    pg.click('#storyShare'); pg.wait_for_timeout(300)
    sh = pg.evaluate("window._shared")
    check(tag + ': Share hands a PNG file to the share sheet', sh and sh[0][1] == 'image/png' and sh[0][0].startswith('run-the-weights-story-') and sh[0][2] > 1000, sh)
    with pg.expect_download() as dl: pg.click('#storySave')
    check(tag + ': Save image downloads the PNG', dl.value.suggested_filename.endswith('.png'))
    pg.evaluate("RD.style='bold'")
    pg.click('#storyBack'); pg.wait_for_timeout(200)
    check(tag + ': Back returns to the roundup', pg.is_hidden('#storySheet') and pg.is_visible('#finSheet') and pg.evaluate("document.activeElement.id") == 'finShareBtn')
SAVED = []
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- 1. A normal day with a previous session: last 180 x 5, today 185 x 5 ----------
    ctx, pg, errs = setup(b, {'sets': [[0, 3, [[190, 5]]], [0, 4, [[180, 5], [180, 5], [180, 5]]], [0, 5, [[185, 5], [185, 5]]],
                                       [1, 4, [[100, 8], [100, 8], [100, 8]]], [1, 5, [[100, 9], [100, 8]]]]})
    before = pg.evaluate("localStorage.getItem('monk_sessions_v1')")
    tap_done(pg)
    t = rtext(pg); n0 = pg.evaluate("activeVariant(splitDayExercises('upper-b')[0])"); n1 = pg.evaluate("activeVariant(splitDayExercises('upper-b')[1])")
    check('normal: DONE opens the roundup with focus on the headline', pg.evaluate("[!finSheet.hidden,document.activeElement.id]") == [True, 'finTitle'])
    vol = 185 * 5 * 2 + 100 * 9 + 100 * 8
    check('normal: the headline is pounds moved', pg.inner_text('#finTitle').replace('\n', ' ').upper() == '{:,} LBS MOVED'.format(vol), pg.inner_text('#finTitle'))
    check('normal: the main lift is the first in plan order, with its best set', pg.inner_text('.rd-mn') == n0 + ' 185 x 5', pg.inner_text('.rd-mn'))
    check('normal: last 180 x 5, today 185 x 5 reads Up 5 lb', pg.inner_text('.rd-chg').upper() == 'UP 5 LB', pg.inner_text('.rd-chg'))
    check('normal: no PR when 190 was done before', not pg.query_selector('.rd-badge'))
    check('normal: the next lift shows its change', (n1 + ': Up 1 rep at the same weight') in t, t)
    check('normal: volume against the last time this workout was done', 'Volume down' in t, t)
    check('normal: plan position with block and workouts this week', 'Week 6 of ' in t and 'Block 1' in t and 'workouts this week' in t, t)
    check('normal: at most four lines under the main lift', len(pg.query_selector_all('.rd-ins li')) <= 4)
    check('normal: buttons Share to Story, See your progress, Done, 44 px or more', pg.evaluate("[...document.querySelectorAll('#finSheet .fin-btns button')].map(b=>[b.textContent,b.getBoundingClientRect().height>=44])") == [['Share to Story', True], ['See your progress', True], ['Done', True]])
    check('normal: no NaN, undefined, dashes or exclamation marks', clean(t), t)
    check('normal: no body weight, food or name on the roundup', not re.search(r'calorie|protein|body ?weight', t, re.I))
    check('normal: DONE saved nothing to sets and finished the day', pg.evaluate("localStorage.getItem('monk_sessions_v1')") == before and pg.evaluate("finTimes['2026-11-19|upper-b'].f") == 2)
    pg.screenshot(path=shot('859-normal.png')); story(pg, 'normal')
    # See your progress, then back.
    pg.click('#finProgBtn'); pg.wait_for_timeout(400)
    check('See your progress opens Progress on the main lift', pg.evaluate("document.body.dataset.tab") == 'calendar' and pg.evaluate("document.getElementById('progExPick').value") == pg.evaluate("splitDayExercises('upper-b')[0].id"))
    check('Progress has a way back to the roundup', pg.is_visible('#rdBackProg'))
    pg.click('#rdBackProg'); pg.wait_for_timeout(300)
    check('Back to roundup opens the same roundup', pg.is_visible('#finSheet') and pg.inner_text('.rd-chg').upper() == 'UP 5 LB')
    # Done, then the finished view has a Roundup button, and Reopen still works.
    pg.click('#finSheet .fin-done'); pg.wait_for_timeout(400)
    check('Done closes the roundup and goes to Today', pg.evaluate("finSheet.hidden&&document.body.dataset.tab==='today'"))
    pg.evaluate("wsumOpen({ day: 'upper-b', week: 5, dates: ['2026-11-19'] })"); pg.wait_for_timeout(300)
    pg.click('#wsumRoundup'); pg.wait_for_timeout(300)
    check('the finished workout view opens the roundup again', pg.is_visible('#finSheet') and pg.inner_text('.rd-chg').upper() == 'UP 5 LB')
    check('opened from there, the roundup has Back', pg.evaluate("finSheet.querySelector('.fin-done').textContent") == 'Back')
    pg.click('#finSheet .fin-done'); pg.wait_for_timeout(300)
    check('Back returns to the finished workout view', pg.is_visible('#wsumSheet') and pg.is_hidden('#finSheet'))
    pg.click('#wsumReopen'); pg.wait_for_timeout(400)
    check('Reopen still works after the roundup', not pg.evaluate("finTimes['2026-11-19|upper-b'].f") and pg.evaluate("localStorage.getItem('monk_sessions_v1')") == before)
    tap_done(pg)
    pg.click('#finUndo .swap-undo'); pg.wait_for_timeout(300)
    check('Undo after DONE still works', pg.is_hidden('#finSheet') and not pg.evaluate("(finTimes['2026-11-19|upper-b']||{}).f"))
    check('normal: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- 2. A PR day ----------
    ctx, pg, errs = setup(b, {'sets': [[0, 4, [[180, 5], [180, 5]]], [0, 5, [[185, 5], [180, 5]]], [1, 4, [[100, 8]]], [1, 5, [[100, 8]]]]})
    tap_done(pg); t = rtext(pg)
    check('PR: the PR badge shows with the lift name and set', pg.is_visible('.rd-badge') and (n0 + ' 185 x 5') in pg.inner_text('.rd-pr'), t)
    check('PR: the badge is persimmon with ink text', pg.evaluate("(()=>{const c=getComputedStyle(document.querySelector('.rd-badge'));return [c.backgroundColor,c.color]})()") == ['rgb(242, 85, 44)', 'rgb(20, 20, 20)'])
    check('PR: main lift reads Up 5 lb', pg.inner_text('.rd-chg').upper() == 'UP 5 LB')
    check('PR: clean text', clean(t), t)
    story(pg, 'pr')
    check('PR: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- 3. A first ever log ----------
    ctx, pg, errs = setup(b, {'sets': [[0, 5, [[100, 8], [100, 8]]], [1, 5, [[60, 10]]]]})
    tap_done(pg); t = rtext(pg)
    check('first: says First time logging this', pg.inner_text('.rd-chg').upper() == 'FIRST TIME LOGGING THIS', t)
    check('first: no PR, no change and no volume line without history', not pg.query_selector('.rd-badge') and 'Volume' not in t and 'Up ' not in t, t)
    check('first: clean text', clean(t), t)
    story(pg, 'first')
    check('first: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- 4. A bodyweight heavy day ----------
    ctx, pg, errs = setup(b, {'sets': [[0, 4, [[0, 8], [0, 7]], 'b'], [0, 5, [[0, 10], [0, 9]], 'b'], [1, 5, [[25, 6], [0, 8]], 'b'], [2, 5, [[30, 10]]]]})
    tap_done(pg); t = rtext(pg)
    check('bodyweight: the headline is total reps', pg.inner_text('#finTitle').replace('\n', ' ').upper() == '43 TOTAL REPS', pg.inner_text('#finTitle'))
    check('bodyweight: main lift BW x 10, Up 2 reps', pg.inner_text('.rd-mn') == n0 + ' BW x 10' and pg.inner_text('.rd-chg').upper() == 'UP 2 REPS', [pg.inner_text('.rd-mn'), pg.inner_text('.rd-chg')])
    check('bodyweight: no weight is made up for a bodyweight lift', 'lb' not in pg.inner_text('.rd-main').lower())
    check('bodyweight: clean text', clean(t), t)
    story(pg, 'bodyweight')
    pg.click('#finProgBtn'); pg.wait_for_timeout(400)
    pv = pg.evaluate("document.getElementById('progView').innerText")
    check('bodyweight: Progress now lists the bodyweight lift with its sets in reps', pg.evaluate("document.getElementById('progExPick').value") == pg.evaluate("splitDayExercises('upper-b')[0].id") and 'BW x 10' in pv and 'reps' in pv, pv[:300])
    check('bodyweight: Progress shows no NaN or undefined', not re.search('NaN|undefined|Infinity', pv))
    pg.click('#rdBackProg'); pg.wait_for_timeout(300)
    check('bodyweight: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- 5. A run, and an empty day ----------
    ctx, pg, errs = setup(b, {'sets': [], 'run': {'2026-11-18': {'miles': 3.1, 'secs': 1800, 'hr': None, 'feel': 3}}})
    pg.evaluate("wsumOpen({ date: '2026-11-18' })"); pg.wait_for_timeout(300)
    pg.click('#wsumRoundup'); pg.wait_for_timeout(300); t = rtext(pg)
    check('run: the headline is distance and pace', pg.inner_text('#finTitle').replace('\n', ' ').upper().startswith('3.1 MI RUN, 9:41 PER MI'), pg.inner_text('#finTitle'))
    check('run: effort from how the run felt', 'Run felt easy' in t, t)
    check('run: Share to Story is on', pg.is_enabled('#finShareBtn'))
    check('run: clean text', clean(t), t)
    story(pg, 'run')
    pg.click('#finSheet .fin-done'); pg.wait_for_timeout(200)
    pg.evaluate("wsumClose();wsumOpen({ date: '2026-11-17' })"); pg.wait_for_timeout(300)
    pg.click('#wsumRoundup'); pg.wait_for_timeout(300)
    check('empty day: Share to Story is off, with one line saying why', pg.is_disabled('#finShareBtn') and pg.inner_text('#finShareWhy') in ('Rest day. Nothing to share.', 'Nothing logged, so there is nothing to share.'), pg.inner_text('#finShareWhy'))
    check('empty day: Back returns to the workout view', (pg.click('#finSheet .fin-done') or True) and pg.is_visible('#wsumSheet'))
    check('run: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- 6. DONE still finishes when the roundup throws ----------
    ctx, pg, errs = setup(b, {'sets': [[0, 5, [[100, 8], [100, 8]]]]})
    pg.evaluate("window.rdBuild=function(){throw new Error('broken roundup')};0")
    tap_done(pg)
    check('roundup throws: the day is still finished', pg.evaluate("finTimes['2026-11-19|upper-b'].f") == 2)
    check('roundup throws: a plain card says so, Undo is offered', pg.inner_text('#finTitle').upper() == 'WORKOUT FINISHED.' and pg.is_visible('#finUndo'))
    pg.click('#finSheet .fin-done'); pg.wait_for_timeout(300)
    check('roundup throws: Done still goes to Today', pg.evaluate("finSheet.hidden&&document.body.dataset.tab==='today'"))
    check('roundup throws: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
print('Samples:'); [print(' ', f) for f in SAVED]
sys.exit(1 if done() else 0)
