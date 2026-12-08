"""8.82 accounts and backup, Labs flag accounts_backup, against tests/acct_server.js (real server code, fake database
and mail, no network). As a user at 390: with the flag off nothing shows and nothing is called. With it on: first sign
in with local data uploads it and changes no existing key. A wrong, a reused and an expired code are refused; a fourth
code in the hour is refused. A second phone with newer data gets the choice screen before anything changes; Keep this
phone keeps the old backup aside. The first phone then gets the choice instead of overwriting; Use backup saves this
phone aside first and restores. Missing env vars and a down endpoint show a plain line and the app works."""
import sys, os, json, subprocess, time, urllib.request; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P, P2 = 8812, 8813
URL_A, URL_B = 'http://localhost:%d/index.html' % P, 'http://localhost:%d/index.html' % P2
KEYS = "JSON.stringify(Object.keys(localStorage).filter(k=>!k.startsWith('monk_labs_')).sort().map(k=>[k,localStorage.getItem(k)]))"
def srv(path, body=None, port=P):
    req = urllib.request.Request('http://localhost:%d%s' % (port, path), data=json.dumps(body or {}).encode(), method='POST', headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req).read())
def start(port, *extra):
    p = subprocess.Popen(['node', os.path.join(ROOT, 'tests', 'acct_server.js'), str(port)] + list(extra), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for _ in range(50):
        try: urllib.request.urlopen('http://localhost:%d/index.html' % port); return p
        except Exception: time.sleep(0.1)
    return p
def settings(pg):
    pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(200)
def unlock(pg, flag=True):
    settings(pg)
    for _ in range(7): pg.click('#settingsVersion')
    pg.fill('#labsPass', 'test-only-pass'); pg.click('#labsGo'); pg.wait_for_timeout(400)
    if flag: pg.click('#labsPanel button[data-n="accounts_backup"]'); pg.wait_for_timeout(200)
def msg(pg): return pg.inner_text('#acctMsg')
def sign_in(pg, email, port=P):
    pg.fill('#acctEmail', email); pg.click('#acctSend'); pg.wait_for_timeout(400)
    code = srv('/__test/mail', port=port)['code']
    pg.fill('#acctCode', code); pg.click('#acctSignIn'); pg.wait_for_timeout(900)
    return code
a, b2 = start(P), start(P2, '--noenv')
try:
  with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, url=URL_A)
    calls = []
    pg.on('request', lambda r: calls.append(r.url) if '/api/account' in r.url else None)
    before = pg.evaluate(KEYS)
    # Flag off: nothing shows, nothing is called.
    settings(pg)
    check('flag off: the backup panel is hidden', not pg.is_visible('#acctPanel'))
    pg.evaluate("acctTick()"); pg.wait_for_timeout(200)
    check('flag off: no call to the accounts endpoint', not calls, calls)
    check('flag off: no new key', pg.evaluate(KEYS) == before)
    # Flag on: sign in with local data, first upload, existing keys unchanged.
    pg.evaluate("closeSettingsModal()"); unlock(pg)
    check('flag on: the panel asks for an email', pg.is_visible('#acctEmail'))
    pg.fill('#acctEmail', 'me@example.com'); pg.click('#acctSend'); pg.wait_for_timeout(400)
    m1 = srv('/__test/mail')
    check('Send code sends one email to that address', m1['count'] == 1 and m1['to'] == 'me@example.com')
    wrong = '111111' if m1['code'] != '111111' else '222222'
    pg.fill('#acctCode', wrong); pg.click('#acctSignIn'); pg.wait_for_timeout(400)
    check('a wrong code is refused', 'not right' in msg(pg), msg(pg))
    pg.fill('#acctCode', m1['code']); pg.click('#acctSignIn'); pg.wait_for_timeout(1200)
    st = srv('/__test/state')
    check('first sign in with local data uploads it as the first backup', len([s for s in st['snaps'] if s['kind'] == 'backup']) == 1 and st['snaps'][0]['counts']['sets'] > 0, st)
    check('and says what was saved', msg(pg).startswith('Saved: ') and 'sets' in msg(pg), msg(pg))
    check('Signed in as shows the email', 'Signed in as me@example.com' in pg.inner_text('#acctPanel'))
    check('snapshot: every existing key is unchanged after sign in and upload', pg.evaluate(KEYS) == before)
    check('the session is not in an export', 'session' not in json.dumps(pg.evaluate("buildBackupData()")).lower().replace('sessions', '').replace('sessionprefs', '').replace('sessiontimes', '').replace('sessionshape', '').replace('quicklogsession', '').replace('sessionsets', ''))
    # Reused code: sign out, then the used code again.
    pg.click('#acctOut'); pg.wait_for_timeout(400)
    pg.evaluate("_acct.email='me@example.com';acctGo('code')")
    pg.fill('#acctCode', m1['code']); pg.click('#acctSignIn'); pg.wait_for_timeout(400)
    check('a used code is refused', 'expired or was used' in msg(pg), msg(pg))
    # Expired code.
    pg.fill('#acctEmail', 'me@example.com'); pg.click('#acctSend'); pg.wait_for_timeout(400)
    m2 = srv('/__test/mail'); srv('/__test/clock', {'ms': 16 * 60 * 1000})
    pg.fill('#acctCode', m2['code']); pg.click('#acctSignIn'); pg.wait_for_timeout(400)
    check('a code after 15 minutes is refused', 'expired' in msg(pg), msg(pg))
    # Rate limit: the third code in the hour works, the fourth does not.
    pg.fill('#acctEmail', 'me@example.com'); pg.click('#acctSend'); pg.wait_for_timeout(400)
    check('a third code in the hour is sent', pg.is_visible('#acctCode'))
    pg.click('#acctResend'); pg.fill('#acctEmail', 'me@example.com'); pg.click('#acctSend'); pg.wait_for_timeout(400)
    check('a fourth code in the hour is refused', 'Too many tries' in msg(pg) and srv('/__test/mail')['count'] == 3, msg(pg))
    check('no page errors', not errs, errs[:2])
    ctx.close()

    # Two phones on one account. Phone A backs up first.
    ca, pa, ea = page(b, 390, 844, url=URL_A)
    unlock(pa); sign_in(pa, 'two@example.com')
    check('phone A: first backup saved', len([s for s in srv('/__test/state')['snaps'] if s['kind'] == 'backup']) == 2)
    a_sessions = pa.evaluate("localStorage.getItem('monk_sessions_v1')")
    # Phone B has newer local data: one more logged set.
    cb, pb, eb = page(b, 390, 844, url=URL_A)
    pb.evaluate("""()=>{const id=Object.keys(sessions).find(k=>(sessions[k]||[]).length);sessions[id].push(Object.assign({},sessions[id][sessions[id].length-1],{week:(sessions[id][sessions[id].length-1].week||0)+1}));saveSessions()}""")
    b_before = pb.evaluate(KEYS)
    unlock(pb); sign_in(pb, 'two@example.com')
    check('phone B with different data: the choice screen shows', pb.is_visible('#acctUseCloud') and pb.is_visible('#acctKeepPhone'))
    check('phone B: nothing changed before the choice', pb.evaluate(KEYS) == b_before)
    asides = lambda: len([s for s in srv('/__test/state')['snaps'] if s['kind'] == 'aside'])
    n_aside = asides()
    pb.click('#acctKeepPhone'); pb.wait_for_timeout(800)
    check('Keep this phone: the old backup is kept aside', asides() == n_aside + 1, srv('/__test/state'))
    check('Keep this phone: phone B data unchanged', pb.evaluate(KEYS) == b_before)
    # Phone A saves again: the cloud is newer, so it must ask, not overwrite.
    pa.evaluate("localStorage.setItem('monk_week_note_test','x')")   # harmless change so A wants to upload
    pa.evaluate("closeSettingsModal&&closeSettingsModal()"); pa.evaluate("buildBackupData=(f=>()=>Object.assign(f(),{touch:1}))(buildBackupData)")
    pa.evaluate("acctTick()"); pa.wait_for_timeout(1200); settings(pa)
    check('phone A: a newer cloud shows the choice instead of overwriting', pa.is_visible('#acctUseCloud'))
    check('phone A: its data is unchanged while it asks', pa.evaluate("localStorage.getItem('monk_sessions_v1')") == a_sessions)
    n_aside = asides()
    pa.click('#acctUseCloud'); pa.wait_for_timeout(1200)
    check('Use backup: phone A is saved aside first', asides() == n_aside + 1)
    check('Use backup: phone A now has phone B sessions', json.loads(pa.evaluate("localStorage.getItem('monk_sessions_v1')")) == json.loads(pb.evaluate("localStorage.getItem('monk_sessions_v1')")))
    check('Use backup: says what happened', 'Restored from your backup' in msg(pa), msg(pa))
    # Sign out everywhere and delete.
    pb.click('#acctOutAll'); pb.wait_for_timeout(500)
    check('Sign out everywhere ends every session', srv('/__test/state')['sessions'] == 0)
    sign_in(pb, 'two@example.com'); pb.wait_for_timeout(300)
    if pb.is_visible('#acctKeepPhone'): pb.click('#acctKeepPhone'); pb.wait_for_timeout(600)
    pb.click('#acctDel'); pb.click('#acctDelNo')
    check('Delete asks first and Keep it cancels', pb.is_visible('#acctSaveNow'))
    pb.click('#acctDel'); pb.click('#acctDelYes'); pb.wait_for_timeout(600)
    check('Delete removes the account on the server', 'deleted' in msg(pb) and srv('/__test/state')['users'] < 2)
    check('Delete leaves this phone data', pb.evaluate(KEYS) == b_before)
    check('no page errors on either phone', not ea and not eb, (ea + eb)[:2])
    ca.close(); cb.close()

    # Missing env vars: the feature turns itself off, the app works.
    cc, pc, ec = page(b, 390, 844, url=URL_B)
    unlock(pc); pc.fill('#acctEmail', 'me@example.com'); pc.click('#acctSend'); pc.wait_for_timeout(500)
    check('missing env vars: Backup is off on this server', 'off on this server' in msg(pc), msg(pc))
    pc.evaluate("closeSettingsModal()"); go(pc, 'training')
    check('missing env vars: the app still works', pc.evaluate("document.querySelectorAll('.lift-name').length") > 0 and not ec, ec[:2])
    cc.close()
    # Endpoint down: unreachable, and a server failure.
    cd, pd, ed = page(b, 390, 844, url=URL_A)
    unlock(pd)
    pd.route('**/api/account', lambda r: r.abort())
    pd.fill('#acctEmail', 'down@example.com'); pd.click('#acctSend'); pd.wait_for_timeout(500)
    check('endpoint unreachable: a plain line, nothing lost', 'not available right now' in msg(pd), msg(pd))
    pd.unroute('**/api/account'); srv('/__test/down', {'down': True})
    pd.click('#acctSend'); pd.wait_for_timeout(500)
    check('server failure: the same plain line', 'not available right now' in msg(pd), msg(pd))
    srv('/__test/down', {'down': False})
    pd.evaluate("closeSettingsModal()"); go(pd, 'today')
    check('endpoint down: the app still works', not ed, ed[:2])
    cd.close(); b.close()
finally:
    a.terminate(); b2.terminate()
done()
