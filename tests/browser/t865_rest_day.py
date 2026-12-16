"""8.65 rest day logging, as a user at 390 on Thursday Nov 19 2026 (a rest day on the default split).
1. Log a lift on the rest day: Log a lift, pick a workout, log a set, DONE, reload: it persists, the day reads Rest day,
   logged, the strip has a check, Reopen works. Share is off with a reason before anything is logged.
2. Log a 45 minute bike, reload, it persists, the roundup headline is 45 MIN BIKE and Share is on.
3. A lift and cardio on one day: both on the roundup and on the story image in all three styles.
4. Cardio for a past day through the Day picker lands on that day, and on a past rest day (upper lower, Wednesday).
5. Edit and delete cardio: strip, counts and the streak follow. Undo brings it back.
6. No NaN, undefined, dash or exclamation mark in new text; cardio leaves every lift number alone.
Samples of a cardio only card and a lift plus cardio card go to ~/Desktop/RTW-queue/share-samples/."""
import sys, os, re, json, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
OUT = os.path.expanduser('~/Desktop/RTW-queue/share-samples'); os.makedirs(OUT, exist_ok=True)
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
REC = r"""window._ft=[];const _f=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t,x,y){if(this.canvas.id==='storyCanvas')window._ft.push(String(t));return _f.apply(this,arguments)};"""
CARDIO = "(JSON.parse(localStorage.getItem('monk_cardio_v1')||'{}').list||[])"
#  Every lift number cardio must leave alone: targets, suggestions, best estimated max, week volume, PR lines.
LIFTNUMS = """(()=>{const o={vol:planWeekVolume(currentTrainWeek)};splitDayIds().forEach(d=>{try{buildSession(d,currentTrainWeek).list.forEach(x=>{const h=getHistory(x.id)||[];
  let t=null,n=null;try{t=JSON.stringify(getSessionTarget(x,h))}catch(e){}try{n=JSON.stringify(nextSuggestion(x,h[h.length-1]))}catch(e){}
  o[x.id]=[t,n,h.map(e=>entryBestE1rm(e)).join(',')]})}catch(e){}});return JSON.stringify(o)})()"""
TODAY, TUE, WED = '2026-11-19', '2026-11-17', '2026-11-18'
def bad(t): return re.search(r'NaN|undefined|Infinity|[‐-―−!]| - ', t)
def user(b, split=None, running=True):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(INIT + ("localStorage.setItem('monk_running_v1','1');" if running else '')); pg.add_init_script(REC)
    pg.goto(URL); pg.wait_for_timeout(1300)
    if split: pg.evaluate("s=>setSplit(s)", split); pg.reload(); pg.wait_for_timeout(1300)
    pg.evaluate(CLOSE)
    return ctx, pg, errs
def reload(pg): pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
def card(pg): return pg.inner_text('#todayRest')
def strip_day(pg, i): return pg.evaluate("i=>{const b=document.querySelectorAll('.ws .wg-day')[i];return {t:b.innerText.replace(/\\n/g,' '),done:!!b.querySelector('svg')||b.classList.contains('done'),label:b.getAttribute('aria-label')}}", i)
def log_cardio(pg, host, act, mins, dist=None, eff=None, day=None):
    pg.click(host + ' .rest-log-cardio'); pg.wait_for_timeout(200)
    if day: pg.select_option('#cdDate', day)
    pg.click('#cdActs [data-a="%s"]' % act); pg.fill('#cdMin', str(mins))
    if dist is not None: pg.fill('#cdDist', str(dist))
    if eff is not None: pg.select_option('#cdEff', str(eff))
    pg.click('#cdSave'); pg.wait_for_timeout(300)
def lift_on_rest(pg, host='#todayRest'):
    pg.click(host + ' .rest-log-lift'); pg.wait_for_timeout(200)
    names = pg.evaluate("h=>[...document.querySelectorAll(h+' .rest-pick button')].map(b=>b.textContent)", host)
    pg.click(host + ' .rest-pick button >> nth=0'); pg.wait_for_timeout(500)
    pg.evaluate("if(!(PA.wLb>0))PA.wLb=95")  # 8.94: a first time lift starts blank, so type a weight as a user would
    pg.click('#paLogBtn'); pg.wait_for_timeout(300)
    pg.click('#paDoneBtn'); pg.wait_for_timeout(500)
    return names
def roundup(pg, host='#todayRest'):
    pg.click(host + ' .rest-roundup'); pg.wait_for_timeout(500)
    return pg.inner_text('#finSheet') if pg.evaluate("!!window.finSheet&&!finSheet.hidden") else ''
def story(pg, st):
    pg.evaluate("window._ft=[]")
    pg.click('#storySheet .story-styles button[data-s="%s"]' % st) if pg.evaluate("RD.style") != st else pg.evaluate("storyPaint()")
    pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    return [t.upper() for t in pg.evaluate("window._ft")]
def save(pg, name):
    d = pg.evaluate("storyCanvas.toDataURL('image/png')"); fn = os.path.join(OUT, name)
    open(fn, 'wb').write(base64.b64decode(d.split(',')[1])); return fn
SAVED = []
with sync_playwright() as p:
    b = p.chromium.launch()
    # 1. A lift on today's rest day.
    ctx, pg, errs = user(b)
    check('today is a rest day on the default split', pg.evaluate("activeSplit().week[3]") == 'rest')
    c = card(pg)
    check('the rest card offers Log a lift, Log a run and Log cardio', all(pg.is_visible('#todayRest .rest-log-' + k) for k in ['lift', 'run', 'cardio']), c)
    check('the log buttons are 44 px or taller', pg.evaluate("[...document.querySelectorAll('#todayRest .rest-log button')].every(b=>b.getBoundingClientRect().height>=44)"))
    check('nothing logged: Share is off with a one line reason', pg.is_disabled('#todayRest .rest-roundup') and 'Log a lift, run or cardio to share this day.' in c, c)
    names = lift_on_rest(pg)
    check('Log a lift lists each workout of the split once, plus Quick Log', len(names) == len(set(names)) and names[-1] == 'Quick Log' and len(names) == 7, names)
    sets = pg.evaluate("Object.values(JSON.parse(localStorage.monk_sessions_v1)).flat().filter(e=>e&&e.d)").__len__()
    check('the set saved under today, the rest day', pg.evaluate("k=>Object.values(JSON.parse(localStorage.monk_sessions_v1)).flat().some(e=>e&&e.d===k)", TODAY) and sets >= 1)
    check('DONE opened the roundup', pg.evaluate("!finSheet.hidden"))
    pg.evaluate("finClose(true)"); reload(pg)
    c = card(pg)
    check('after reload the day reads Rest day, logged', c.startswith('Rest day, logged') and 'Lifts: 1 set' in c, c[:120])
    check('the Today heading no longer reads as an empty rest day', pg.inner_text('#tbHello').upper().startswith('REST DAY, LOGGED'), pg.inner_text('#tbHello'))
    sd = strip_day(pg, 3)
    check('the strip shows Thursday done with a check', sd['done'], sd)
    check('Share is on once something is logged', not pg.is_disabled('#todayRest .rest-roundup'))
    check('Reopen is offered for the lift on the rest day', pg.is_visible('#todayB .tb-reopen'), pg.inner_text('#todayB')[:300])
    pg.click('#todayB .tb-reopen'); pg.wait_for_timeout(500)
    check('Reopen goes back into the workout on the Lift tab', pg.evaluate("document.body.dataset.tab") == 'training' and pg.is_visible('#paLogBtn'))
    pg.click('#paDoneBtn'); pg.wait_for_timeout(500); pg.evaluate("finClose(true)")
    check('no page errors (lift)', not errs, errs[:3]); ctx.close()

    # 2. A 45 minute bike on today's rest day.
    ctx, pg, errs = user(b)
    nums0 = pg.evaluate(LIFTNUMS); strk0 = pg.evaluate("weekStreak()"); sess0 = pg.evaluate("paSessionsIn('2026-11-16','2026-11-23')")
    log_cardio(pg, '#todayRest', 'bike', 45)
    check('the cardio sheet closed after Save', not pg.is_visible('#cardioSheet'))
    cl = pg.evaluate(CARDIO)
    check('cardio saved in monk_cardio_v1 under today', len(cl) == 1 and cl[0]['d'] == TODAY and cl[0]['a'] == 'bike' and cl[0]['m'] == 45, cl)
    reload(pg)
    c = card(pg)
    check('after reload the bike persists on the rest card', 'Bike 45 min' in c and c.startswith('Rest day, logged'), c[:160])
    check('the strip marks Thursday done', strip_day(pg, 3)['done'], strip_day(pg, 3))
    check('the week counts the logged rest day as a session', pg.evaluate("paSessionsIn('2026-11-16','2026-11-23')") == sess0 + 1, [sess0, pg.evaluate("paSessionsIn('2026-11-16','2026-11-23')")])
    check('cardio changed no lift number', pg.evaluate(LIFTNUMS) == nums0)
    check('no lift history was written by cardio', pg.evaluate("localStorage.getItem('monk_sessions_v1')") in (None, '{}'), pg.evaluate("localStorage.getItem('monk_sessions_v1')"))
    r = roundup(pg)
    check('the roundup headline is 45 MIN BIKE', re.search(r'\b45\b\s*\n?\s*MIN BIKE', r.upper()) is not None, r[:200])
    check('the roundup counts the rest day next to planned workouts', 'plus 1 rest day logged' in r, r)
    check('Share is on in the roundup', pg.is_visible('#finShareBtn') and not pg.is_disabled('#finShareBtn'))
    check('no dash, exclamation mark, NaN or undefined in the roundup', not bad(r), r)
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    for st in ['bold', 'clean', 'lifts']:
        ft = story(pg, st)
        check('cardio only %s: a BIKE row with 45 MIN is drawn' % st, 'BIKE' in ft and '45 MIN' in ft, ft)
        check('cardio only %s: no dash, exclamation mark, NaN or undefined' % st, not any(bad(t) for t in ft), ft)
        SAVED.append(save(pg, 'cardio-only-%s.png' % st))
    pg.click('#storySheet button[onclick*="storyClose"], #storySheet .story-back'); pg.wait_for_timeout(200)
    check('no page errors (cardio)', not errs, errs[:3]); ctx.close()

    # 3. A lift and cardio on the same day.
    ctx, pg, errs = user(b)
    lift_on_rest(pg); pg.evaluate("finClose(true)"); go(pg, 'today')
    log_cardio(pg, '#todayRest', 'row', 20, dist=3, eff=7)
    c = card(pg)
    check('both show on the rest card', 'Lifts: 1 set' in c and 'Row 20 min, 3 mi' in c, c)
    r = roundup(pg)
    check('lift plus cardio: the lift keeps the headline', 'LBS MOVED' in r.upper() and 'MIN ROW' not in r.upper(), r[:200])
    check('lift plus cardio: a cardio line is added', 'Cardio: Row 20 min, 3 mi' in r, r)
    check('lift plus cardio: the rest day is not counted twice', 'rest day logged' not in r, r)
    check('lift plus cardio: the cardio effort is listed', 'row effort 7 of 10' in r.lower(), r)
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    for st in ['bold', 'clean', 'lifts']:
        ft = story(pg, st)
        check('lift plus cardio %s: the lift row and a ROW 20 MIN row are drawn' % st, pg.evaluate("FIN.rd.lifts[0].name.toUpperCase()") in ft and 'ROW' in ft and '20 MIN' in ft and not any('MOVED' in t for t in ft), ft)
        check('lift plus cardio %s: no dash, exclamation mark, NaN or undefined' % st, not any(bad(t) for t in ft), ft)
        SAVED.append(save(pg, 'lift-plus-cardio-%s.png' % st))
    check('no page errors (lift plus cardio)', not errs, errs[:3]); ctx.close()

    # 4. Past days through the Day picker, and a past rest day.
    ctx, pg, errs = user(b)
    log_cardio(pg, '#todayRest', 'swim', 30, day=TUE)
    cl = pg.evaluate(CARDIO)
    check('cardio picked for Tuesday through the Day picker lands on Tuesday', len(cl) == 1 and cl[0]['d'] == TUE, cl)
    check('today stays an empty rest day', not card(pg).startswith('Rest day, logged'))
    opts = pg.evaluate("[...document.querySelectorAll('#cdDate option')].map(o=>o.value)")
    check('the Day picker never offers a day after today', all(k <= TODAY for k in opts), opts)
    ctx.close()
    ctx, pg, errs = user(b, split='upper-lower')
    check('Wednesday is a rest day on upper lower', pg.evaluate("activeSplit().week[2]") == 'rest')
    pg.click('.ws .wg-day >> nth=2'); pg.wait_for_timeout(300)
    check('a past rest day offers the three log buttons', all(pg.is_visible('#todayB .rest-log-' + k) for k in ['lift', 'run', 'cardio']), pg.inner_text('#todayB')[:300])
    log_cardio(pg, '#todayB', 'walk', 40)
    cl = pg.evaluate(CARDIO)
    check('cardio on the past rest day saves under that date', len(cl) == 1 and cl[0]['d'] == WED, cl)
    reload(pg); pg.click('.ws .wg-day >> nth=2'); pg.wait_for_timeout(300)
    check('after reload the past rest day reads Rest day, logged with the walk', 'REST DAY, LOGGED' in pg.inner_text('#todayB').upper() and 'Walk 40 min' in pg.inner_text('#todayB'), pg.inner_text('#todayB')[:300])
    sd = strip_day(pg, 2)
    check('the strip marks Wednesday logged with a check', sd['done'] and 'Logged' in sd['t'] and 'logged' in sd['label'], sd)
    # A lift on the past rest day, then Reopen.
    lift_on_rest(pg, '#todayB')
    ent = pg.evaluate("Object.values(JSON.parse(localStorage.monk_sessions_v1)).flat().filter(e=>e&&e.d).map(e=>e.d)")
    check('a lift on the past rest day saves under Wednesday', ent and all(d == WED for d in ent), ent)
    pg.evaluate("finClose(true)"); go(pg, 'today'); pg.click('.ws .wg-day >> nth=2'); pg.wait_for_timeout(300)
    t = pg.inner_text('#todayB')
    check('the past rest day with a lift offers Reopen', 'Reopen workout' in t, t[:300])
    pg.click('#todayB .tb-logfor:has-text("Reopen workout")'); pg.wait_for_timeout(500)
    check('Reopen on the past rest day opens the workout on the Lift tab under Wednesday', pg.evaluate("document.body.dataset.tab") == 'training' and pg.evaluate("liftLogDate()") == WED, [pg.evaluate("document.body.dataset.tab"), pg.evaluate("liftLogDate()")])
    check('no page errors (past days)', not errs, errs[:3]); ctx.close()

    # 5. Edit and delete.
    ctx, pg, errs = user(b)
    log_cardio(pg, '#todayRest', 'elliptical', 25)
    s1 = pg.evaluate("paSessionsIn('2026-11-16','2026-11-23')")
    pg.click('#todayRest .rest-item button'); pg.wait_for_timeout(200)
    check('Edit opens the cardio sheet filled in, with Delete', pg.is_visible('#cardioSheet') and pg.input_value('#cdMin') == '25' and pg.is_visible('#cdDel') and pg.inner_text('#cardioTitle') == 'Edit cardio')
    pg.click('#cdCancel'); pg.wait_for_timeout(150)
    check('Cancel closes the sheet and changes nothing', not pg.is_visible('#cardioSheet') and pg.evaluate(CARDIO)[0]['m'] == 25)
    pg.click('#todayRest .rest-item button'); pg.wait_for_timeout(150)
    pg.go_back(); pg.wait_for_timeout(300)
    check('the back gesture closes the cardio sheet and stays in the app', not pg.is_visible('#cardioSheet') and pg.url.endswith('index.html'))
    pg.click('#todayRest .rest-item button'); pg.wait_for_timeout(150)
    pg.fill('#cdMin', '35'); pg.click('#cdActs [data-a="stair"]'); pg.click('#cdSave'); pg.wait_for_timeout(300)
    cl = pg.evaluate(CARDIO)
    check('the edit saved in place, one entry', len(cl) == 1 and cl[0]['m'] == 35 and cl[0]['a'] == 'stair', cl)
    check('the card shows the edit', 'Stair climber 35 min' in card(pg), card(pg))
    for v, msg in [('', 'Add how many minutes.'), ('0', 'Minutes needs to be a whole number above zero.'), ('abc', 'Minutes needs to be a whole number above zero.')]:
        pg.click('#todayRest .rest-log-cardio'); pg.wait_for_timeout(150); pg.fill('#cdMin', v); pg.click('#cdSave'); pg.wait_for_timeout(150)
        check('minutes %r is refused with a plain reason' % v, pg.inner_text('#cdMsg') == msg and len(pg.evaluate(CARDIO)) == 1, pg.inner_text('#cdMsg'))
        pg.click('#cdCancel')
    pg.click('#todayRest .rest-item button'); pg.wait_for_timeout(150); pg.click('#cdDel'); pg.wait_for_timeout(300)
    check('Delete removes it', pg.evaluate(CARDIO) == [])
    check('after delete the day is an empty rest day again', not card(pg).startswith('Rest day, logged') and not strip_day(pg, 3)['done'], card(pg)[:80])
    check('after delete the week count drops by one', pg.evaluate("paSessionsIn('2026-11-16','2026-11-23')") == s1 - 1)
    check('Undo is offered', 'Undo' in pg.inner_text('#swapToast'))
    pg.click('#swapToast .swap-undo'); pg.wait_for_timeout(300)
    check('Undo brings the cardio back with its check', len(pg.evaluate(CARDIO)) == 1 and strip_day(pg, 3)['done'])
    reload(pg)
    check('after reload the undone delete stays', 'Stair climber 35 min' in card(pg))
    # Backups: cardio goes out and comes back, older backups still load.
    pg.evaluate("window._dl=null;const u=URL.createObjectURL;URL.createObjectURL=b=>{b.text().then(t=>window._dl=t);return u.call(URL,b)};exportData();0"); pg.wait_for_timeout(500)
    bk = json.loads(pg.evaluate("window._dl") or '{}')
    check('a backup carries the cardio list', len(bk.get('cardio', {}).get('list', [])) == 1, bk.get('cardio'))
    bad_in = {'v': 1, 'list': [{'id': "x');alert(1);('", 'd': TUE, 'a': 'bike', 'm': 10}, {'id': 'ok', 'd': "2026-11-16');alert(1);('", 'a': 'bike', 'm': 10}]}
    got = pg.evaluate("v=>cleanCardio(v)", bad_in)
    check('imported cardio with a quote in its id or date is made safe', len(got) == 1 and re.match(r'^[A-Za-z0-9_]+$', got[0]['id']) and got[0]['d'] == TUE, got)
    check('no page errors (edit and delete)', not errs, errs[:3]); ctx.close()

    # 6. Runs off: no Log a run button, the other two stay.
    ctx, pg, errs = user(b, running=False)
    check('with running off the rest card offers Log a lift and Log cardio only', pg.is_visible('#todayRest .rest-log-lift') and pg.is_visible('#todayRest .rest-log-cardio') and not pg.is_visible('#todayRest .rest-log-run'))
    txt = pg.evaluate("document.getElementById('cardioSheet').innerText + document.getElementById('todayRest').innerText")
    check('no dash or exclamation mark in the new text', not bad(txt), txt)
    ctx.close()
    b.close()
print('samples:'); [print(' ', f) for f in SAVED]
done()
