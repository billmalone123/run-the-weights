"""8.92 Other session (queue Item 5). Log a session with a name, minutes and optional effort (yoga, Pilates, a walk, a
class) from the rest day card next to Log a run and Log cardio, or from the Run tab under the run log. It is a cardio
entry with activity other and a name (nm), so nothing else reads it differently. Each one counts as one win in the
WINS TODAY chip and shows by name on the roundup and the story card, for today or a past day. Plain cardio still
counts no win. Reload, export and restore carry it; an old backup restores as before; an existing profile and an
existing cardio entry stay byte for byte identical."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
DUMP = "JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]))"
SKIP = ('monk_mode_last_tab_v1', 'monk_mode_last_day_v1')
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none');finClose()"
CARDIO = "(JSON.parse(localStorage.getItem('monk_cardio_v1')||'{}').list||[])"
REC = r"""window._ft=[];const _f=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t,x,y){if(this.canvas.id==='storyCanvas')window._ft.push(String(t));return _f.apply(this,arguments)};"""
TUE = '2026-11-17'
def bad(t): return re.search(r'NaN|undefined|Infinity|[‐-―−!]| - ', t)
def user(b, running=True, extra=''):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(INIT + ("localStorage.setItem('monk_running_v1','1');" if running else '') + extra); pg.add_init_script(REC)
    pg.goto(URL); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    return ctx, pg, errs
def stored(pg): return [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in SKIP]
def wins(pg, k): return pg.evaluate("k=>{restRoundup(k);return [storyWins(FIN.rd),storyChip(FIN.rd),storyRows(FIN.rd),FIN.rd.title]}", k)
def story_text(pg):
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    pg.evaluate("window._ft=[]"); pg.evaluate("storyPaint()"); pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
    return pg.evaluate("window._ft")
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- log it on today's rest day ----------
    ctx, pg, errs = user(b)
    pg.evaluate("goTab('today')"); pg.wait_for_timeout(400)
    check('today is a rest day', pg.evaluate("activeSplit().week[3]") == 'rest')
    btns = pg.evaluate("[...document.querySelectorAll('#todayRest .rest-log button')].map(b=>b.textContent)")
    check('Log a session sits next to Log a run and Log cardio', btns == ['Log a lift', 'Log a run', 'Log cardio', 'Log a session'], btns)
    check('the new button is 44 px or taller', pg.evaluate("document.querySelector('#todayRest .rest-log-session').getBoundingClientRect().height") >= 44)
    pg.click('#todayRest .rest-log-session'); pg.wait_for_timeout(200)
    check('the sheet reads Log a session with a Name field', pg.inner_text('#cardioTitle') == 'Log a session' and pg.is_visible('#cdName') and not pg.is_visible('#cdActs') and not pg.is_visible('#cdDist') and pg.is_visible('#cdEff'))
    check('the sheet has no dash or exclamation mark', not bad(pg.inner_text('#cardioSheet')) and not bad(pg.get_attribute('#cdName', 'placeholder')))
    pg.fill('#cdMin', '45'); pg.click('#cdSave'); pg.wait_for_timeout(200)
    check('a name is needed', pg.inner_text('#cdMsg') == 'Add a name, like yoga or a class.' and pg.is_visible('#cardioSheet'))
    before_lifts = pg.evaluate("planWeekVolume(currentTrainWeek)")
    pg.fill('#cdName', 'Yoga'); pg.select_option('#cdEff', '7'); pg.click('#cdSave'); pg.wait_for_timeout(300)
    c = pg.evaluate(CARDIO)
    check('saved as one entry: other, Yoga, 45 min, effort 7', len(c) == 1 and c[0]['a'] == 'other' and c[0]['nm'] == 'Yoga' and c[0]['m'] == 45 and c[0]['eff'] == 7 and c[0]['mi'] == 0, c)
    check('the rest card lists Yoga 45 min', 'Yoga 45 min' in pg.inner_text('#todayRest'))
    check('lift numbers are untouched', pg.evaluate("planWeekVolume(currentTrainWeek)") == before_lifts)
    w = wins(pg, '2026-11-19')
    check('one win: 1 WIN TODAY', w[0] == 1 and w[1] == '1 WIN TODAY', w)
    check('the card row and the title read Yoga', {'n': 'Yoga', 'v': '45 min'} in w[2] and w[3] == 'Yoga', w)
    ft = story_text(pg); up = [t.upper() for t in ft]
    check('the story card shows Yoga and 1 WIN TODAY', any('YOGA' in u for u in up) and any('1 WIN TODAY' in u for u in up), ft)
    check('the story card has no dash, NaN or undefined', not any(bad(t) for t in ft), [t for t in ft if bad(t)])
    pg.evaluate(CLOSE); pg.evaluate("goTab('today')"); pg.wait_for_timeout(300)
    # plain cardio still counts no win
    pg.click('#todayRest .rest-log-cardio'); pg.wait_for_timeout(200)
    check('Log cardio is unchanged: activity pills, distance, no name', pg.inner_text('#cardioTitle') == 'Log cardio' and pg.is_visible('#cdActs') and pg.is_visible('#cdDist') and not pg.is_visible('#cdName'))
    pg.click('#cdActs [data-a="bike"]'); pg.fill('#cdMin', '20'); pg.click('#cdSave'); pg.wait_for_timeout(300)
    w = wins(pg, '2026-11-19')
    check('a bike ride adds no win, still 1 WIN TODAY', w[0] == 1 and {'n': 'Bike', 'v': '20 min'} in w[2], w)
    check('the bike entry has no name field', 'nm' not in [x for x in pg.evaluate(CARDIO) if x['a'] == 'bike'][0])
    check('a lift tag, a session and a bike: 2 wins', pg.evaluate("storyWins({lifts:[{tag:'NEW'},{tag:null}],run:null,cardio:[{a:'other',nm:'Pilates',m:30},{a:'bike',m:20}]})") == 2)
    check('two sessions: 2 wins', pg.evaluate("storyWins({lifts:[],run:{miles:3},cardio:[{nm:'Yoga',m:30},{nm:'Class',m:45}]})") == 3)
    # edit
    pg.evaluate(CLOSE); pg.evaluate("goTab('today')"); pg.wait_for_timeout(300)
    pg.click('#todayRest .rest-item button[aria-label="Edit Yoga 45 min"]'); pg.wait_for_timeout(200)
    check('Edit opens the session with its name', pg.inner_text('#cardioTitle') == 'Edit session' and pg.input_value('#cdName') == 'Yoga' and pg.inner_text('#cdDel') == 'Delete this session')
    pg.fill('#cdMin', '50'); pg.click('#cdSave'); pg.wait_for_timeout(300)
    check('the edit is saved', [x['m'] for x in pg.evaluate(CARDIO) if x.get('nm') == 'Yoga'] == [50])
    # ---------- a past day, from the Run tab ----------
    pg.evaluate("goTab('running')"); pg.wait_for_timeout(500)
    check('the Run tab offers Log a session under the run log', pg.is_visible('#runSessionWrap .run-session'))
    w0 = wins(pg, TUE); pg.evaluate(CLOSE)
    pg.click('#runSessionWrap .run-session'); pg.wait_for_timeout(200)
    pg.select_option('#cdDate', TUE); pg.fill('#cdName', 'Pilates'); pg.fill('#cdMin', '30'); pg.click('#cdSave'); pg.wait_for_timeout(300)
    check('the past day entry lands on that day', [x['d'] for x in pg.evaluate(CARDIO) if x.get('nm') == 'Pilates'] == [TUE])
    w1 = wins(pg, TUE)
    check('the past day gets one more win', w1[0] == w0[0] + 1, [w0[:2], w1[:2]])
    check('the past day card shows Pilates', {'n': 'Pilates', 'v': '30 min'} in w1[2], w1[2])
    ft = story_text(pg)
    check('the past day story card shows Pilates', any('PILATES' in t.upper() for t in ft), ft)
    # ---------- reload ----------
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    c = pg.evaluate(CARDIO)
    check('reload: both sessions and the bike stay', sorted([x.get('nm', x['a']) for x in c]) == ['Pilates', 'Yoga', 'bike'], c)
    check('reload: still 1 WIN TODAY', wins(pg, '2026-11-19')[1] == '1 WIN TODAY')
    # ---------- export and restore ----------
    data = json.loads(pg.evaluate("JSON.stringify(buildBackupData())"))
    check('the backup carries the names', sorted(x.get('nm', '') for x in data['cardio']['list']) == ['', 'Pilates', 'Yoga'], data['cardio'])
    check('no page errors', not errs, errs[:2]); ctx.close()
    ctx, pg, errs = user(b)
    pg.evaluate("d=>applyBackupData(d)", data); pg.wait_for_timeout(600)
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
    c = pg.evaluate(CARDIO)
    check('restore brings the sessions back with their names', sorted(x.get('nm', x['a']) for x in c) == ['Pilates', 'Yoga', 'bike'], c)
    check('restored: 1 WIN TODAY', wins(pg, '2026-11-19')[1] == '1 WIN TODAY')
    check('restore: no page errors', not errs, errs[:2]); ctx.close()
    # an old backup (no cardio key) on a fresh profile, then one with 8.91 style cardio (no names)
    oldb = json.load(open(os.path.join(HERE, '..', 'fixtures', 'block-complete-backup.json')))
    ctx, pg, errs = user(b)
    pg.evaluate("d=>applyBackupData(d)", oldb); pg.wait_for_timeout(600)
    check('an old backup restores as before, no cardio', pg.evaluate("Object.keys(sessions).length") > 0 and pg.evaluate(CARDIO) == [])
    old91 = dict(oldb, cardio={'v': 1, 'list': [{'id': 'c9', 'd': TUE, 'a': 'other', 'm': 25, 'mi': 0, 'eff': 0, 'note': ''}]})
    pg.evaluate("d=>applyBackupData(d)", old91); pg.wait_for_timeout(600)
    c = pg.evaluate(CARDIO)
    check('older cardio restores unchanged, no name, no win', c == old91['cardio']['list'] and wins(pg, TUE)[2].count({'n': 'Other', 'v': '25 min'}) == 1, c)
    check('old backup: no page errors', not errs, errs[:2]); ctx.close()
    # ---------- running off: still on the rest day card ----------
    ctx, pg, errs = user(b, running=False)
    pg.evaluate("goTab('today')"); pg.wait_for_timeout(400)
    check('running off: Log a session still offered', pg.is_visible('#todayRest .rest-log-session') and not pg.is_visible('#todayRest .rest-log-run'))
    ctx.close()
    # ---------- existing profile and an existing cardio entry: byte for byte ----------
    OLD = '{"v":1,"list":[{"id":"c1","d":"2026-11-18","a":"other","m":30,"mi":0,"eff":5,"note":"stretch"}]}'
    ctx, pg, errs = user(b, extra="if(!localStorage.getItem('monk_cardio_v1'))localStorage.setItem('monk_cardio_v1','%s');" % OLD)
    d0 = stored(pg)
    for t in ['today', 'training', 'running', 'info']: pg.evaluate("goTab('%s')" % t); pg.wait_for_timeout(300)
    pg.evaluate("openSession(todayKey())"); pg.wait_for_timeout(200); pg.click('#cdCancel')
    pg.evaluate("restRoundup('2026-11-18')"); pg.evaluate(CLOSE)
    pg.reload(); pg.wait_for_timeout(1300)
    check('existing profile: storage byte for byte identical', stored(pg) == d0)
    check('an existing Other cardio still reads Other and counts no win', pg.evaluate("cardioTxt(getCardio()[0])") == 'Other 30 min' and wins(pg, '2026-11-18')[2].count({'n': 'Other', 'v': '30 min'}) == 1)
    check('the existing entry exports unchanged', json.dumps(json.loads(pg.evaluate("JSON.stringify(buildBackupData().cardio)")), separators=(',', ':')) == OLD)
    check('existing profile: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
