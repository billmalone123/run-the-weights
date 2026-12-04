"""8.72 old block days open in the summary. A finished block 1 (week 10 ended last week), then START BLOCK 2. In
Progress, a block 1 row opens a read only finished workout view: date, block 1, every lift and set from the archive,
no Roundup, a Back button that returns to Progress, and Reopen off with the closed block reason. The Calendar offers
View workout on a block 1 date too. Block 2 days keep Roundup and Close. Nothing in storage changes."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
BS = open(os.path.join(HERE, 'block_seed.js')).read()
STORE = "JSON.stringify([localStorage.monk_sessions_v1, localStorage.monk_split_history_v1, localStorage.monk_session_times_v1])"
def bad(t): return re.search(r'NaN|undefined|[‐-―−!]| - ', t)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, seed=False); pg.on('dialog', lambda d: d.accept())
    pg.evaluate(BS, {'shift': 1}); pg.reload(); pg.wait_for_timeout(1500); go(pg, 'today')
    pg.click('.blk-go'); pg.wait_for_timeout(600)
    check('block 2 started, block 1 is in the archive', pg.evaluate("blockNum()") == 2 and pg.evaluate("Object.keys(blockArchive()[0].sessions).length") > 0)
    ex = pg.evaluate("Object.keys(blockArchive()[0].sessions).find(id=>EX_BY_ID[id]&&EX_BY_ID[id].maxKey)")
    d = pg.evaluate("(id)=>blockArchive()[0].sessions[id].map(e=>e.d).sort().pop()", ex)
    want = pg.evaluate("(a)=>{const s=blockArchive()[0].sessions;let n=0;Object.keys(s).forEach(id=>(s[id]||[]).forEach(e=>{if(e.d===a[0])n+=finSets(e).length}));return n}", [d])
    s0 = pg.evaluate(STORE)
    go(pg, 'calendar'); pg.wait_for_timeout(300)
    pg.evaluate("(id)=>setProgEx(id)", ex); pg.wait_for_timeout(300)
    btn = pg.query_selector('button.prog-day[aria-label*="block 1"]')
    check('Progress: a block 1 row is a button', btn is not None, pg.evaluate("[...document.querySelectorAll('.prog-day')].map(b=>b.getAttribute('aria-label'))"))
    btn.click(); pg.wait_for_timeout(400)
    w = pg.inner_text('#wsumSheet') if pg.is_visible('#wsumSheet') else ''
    check('it opens the finished workout view, labelled block 1', 'block 1' in w.lower() and 'Nothing logged' not in w, w[:200])
    check('every set of that day from the archive is listed (%d)' % want, pg.evaluate("document.querySelectorAll('#wsumSheet .wsum-sets li').length") == want)
    check('read only: no Roundup, says so', not pg.query_selector('#wsumRoundup') and 'From block 1, read only.' in w)
    ro = pg.query_selector('#wsumReopen')
    check('Reopen follows the rule: off, with the closed block reason', ro is None or (ro.is_disabled() and 'Block 1 is closed' in w), w[-300:])
    check('no dash, exclamation mark, NaN or undefined', not bad(w), w)
    check('a Back button, 44 px', pg.inner_text('#wsumClose') == 'Back' and pg.evaluate("document.getElementById('wsumClose').getBoundingClientRect().height>=44"))
    pg.click('#wsumClose'); pg.wait_for_timeout(300)
    check('Back returns to Progress', not pg.is_visible('#wsumSheet') and pg.evaluate("document.body.dataset.tab") == 'calendar')
    btn = pg.query_selector('button.prog-day[aria-label*="block 1"]'); btn.click(); pg.wait_for_timeout(300)
    pg.go_back(); pg.wait_for_timeout(300)
    check('the back gesture closes it too', not pg.is_visible('#wsumSheet'))
    check('opening it changed nothing stored', pg.evaluate(STORE) == s0)
    # The calendar offers it on a block 1 date.
    html = pg.evaluate("(k)=>{const d=parseDateKey(k);return calWeekGrid(addDays(d,-mondayIndex(d)),{logs:true}).html}", d)
    check('the calendar week of a block 1 date offers View workout for it', ("wsumOpen({ date: '%s' })" % d) in html)
    # A block 2 day keeps Roundup and Close.
    pg.evaluate("(()=>{const t=todayKey();const id='flat-bb-bench';(sessions[id]=sessions[id]||[]).push({d:t,week:0,day:'upper-a',weight:100,reps:5,s1:{w:100,r:5}});saveSessions()})()")
    pg.evaluate("wsumOpen({date:todayKey()})"); pg.wait_for_timeout(300)
    check('a block 2 day keeps Roundup and Close', pg.is_visible('#wsumRoundup') and pg.inner_text('#wsumClose') == 'Close')
    check('no page errors', not errs, errs[:2])
    b.close()
done()
