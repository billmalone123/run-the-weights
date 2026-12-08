"""8.83 Labs counts, flag analytics_debug, against tests/acct_server.js (real api/count.js, fake table). As a user at
390: with the flag off nothing is sent and Settings shows no line. With Labs unlocked and the flag on, Settings says
in plain words what is counted, and an app open, a workout done, a share and a swap are each counted once; each request
carries only the event name. After a reload the passcode is gone from memory, so nothing is sent until it is typed."""
import sys, os, json, subprocess, time, urllib.request; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = 8814; URL = 'http://localhost:%d/index.html' % P
LOG_TODAY = """()=>{const dd=paViewedDay(), ex=splitDayExercises(dd)[0], d=todayKey(), w=(typeof currentWeek==='function'?currentWeek():1);
  const e={d:d,week:w,day:dd,variant:activeVariant(ex),failure:null,weight:100,reps:8,s1:{w:100,r:8},s2:{w:100,r:8}};
  (sessions[ex.id]=sessions[ex.id]||[]).push(e); saveSessions(); invalidateBuild();}"""
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
def counts():
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://localhost:%d/__test/counts' % P, data=b'{}', method='POST')).read())
srv = subprocess.Popen(['node', os.path.join(ROOT, 'tests', 'acct_server.js'), str(P)], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
for _ in range(50):
    try: urllib.request.urlopen(URL); break
    except Exception: time.sleep(0.1)
def actions(pg, lift):
    pg.evaluate(CLOSE); go(pg, 'training')
    ex = pg.evaluate("Object.keys(EX_BY_ID).find(id=>document.querySelector('[data-ex=\"'+id+'\"]'))") or pg.evaluate("(ALL_SLOTS.find(s=>EX_BY_ID[s.id])||{}).id")
    pg.evaluate("(id)=>openSwapSheet(id)", ex); pg.wait_for_timeout(150)
    pg.fill('#swapFind', lift); pg.wait_for_timeout(150)
    row = pg.query_selector('#swapFindRes .swap-row[data-name="%s"]:not([disabled])' % lift)
    if row: row.click(); pg.wait_for_timeout(200); pg.click('#swapSheetChoice .today-start'); pg.wait_for_timeout(300)
    pg.evaluate("shareImage(new Blob(['x'],{type:'image/png'}),'t.png','t',null)"); pg.wait_for_timeout(200)
    pg.evaluate(LOG_TODAY)
    pg.evaluate("PA.day=paViewedDay();try{finDone()}catch(e){}"); pg.wait_for_timeout(400); pg.evaluate("try{finClose()}catch(e){}")
    pg.evaluate(CLOSE)
try:
  with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, url=URL)
    sent = []
    pg.on('request', lambda r: sent.append(r.url) if '/api/count' in r.url else None)
    actions(pg, 'T Bar Row')
    check('flag off: nothing is sent for a swap, a share or a workout done', not sent and not counts()['counts'], sent)
    pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(200)
    check('flag off: Settings shows no counts line', not pg.is_visible('#countLine'))
    for _ in range(7): pg.click('#settingsVersion')
    pg.fill('#labsPass', 'test-only-pass'); pg.click('#labsGo'); pg.wait_for_timeout(400)
    check('Labs on, flag still off: nothing sent', not sent)
    pg.click('#labsPanel button[data-n="analytics_debug"]'); pg.wait_for_timeout(500)
    txt = pg.inner_text('#countLine') if pg.is_visible('#countLine') else ''
    check('flag on: Settings says what is counted', 'app opens, workouts done, shares tapped and swaps used' in txt and 'No name, no workout data and no IP address' in txt, txt)
    check('the line has no dash or exclamation mark', '!' not in txt and ' - ' not in txt and '—' not in txt and '–' not in txt)
    check('flag on: the app open is counted once', counts()['counts'].get('open') == 1, counts())
    actions(pg, 'Seated Cable Row')
    c = counts()
    check('a swap is counted', c['counts'].get('swap') == 1, c)
    check('a share is counted', c['counts'].get('share') == 1, c)
    check('a workout done is counted', c['counts'].get('done') == 1, c)
    check('the open is still counted once', c['counts'].get('open') == 1, c)
    check('each request carries only the event name', all(set(json.loads(x).keys()) == {'event'} for x in c['bodies']), c['bodies'])
    n = len(sent)
    pg.reload(); pg.wait_for_timeout(1300); pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(200)
    check('after a reload nothing is sent without the passcode', len(sent) == n)
    check('and the line asks for the passcode', pg.is_visible('#countPass'))
    pg.fill('#countPass', 'test-only-pass'); pg.click('#countPassGo'); pg.wait_for_timeout(500)
    check('typing it starts counting with this visit open', counts()['counts'].get('open') == 2 and not pg.is_visible('#countPass'))
    check('no page errors', not errs, errs[:2])
    b.close()
finally:
    srv.terminate()
done()
