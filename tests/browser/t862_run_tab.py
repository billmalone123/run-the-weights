"""8.62 Run tab cleanup, as a user at 390 on Thursday Nov 19 2026. One day strip. Tap Monday, Tuesday and Wednesday and
log 3 miles on each from the Log a run button: the Day picker shows that day, the run lands there with a check, the
week's distance goes up by 3 each time, Recent runs lists it with its date, the day stays picked. Reload keeps them.
Edit and delete a past run with Undo, step back a week and log there, come back, log today, future days refused,
no dashes or exclamation marks on the tab. Screenshots go to ~/Desktop/RTW-queue/run-tab/."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
OUT = os.path.expanduser('~/Desktop/RTW-queue/run-tab'); os.makedirs(OUT, exist_ok=True)
RUNS = "JSON.parse(localStorage.getItem('monk_run_logs_v1')||'{}')"
def user(b):
    init = INIT + "localStorage.setItem('monk_running_v1','1');if(!sessionStorage.getItem('x')){sessionStorage.setItem('x','1');localStorage.setItem('monk_run_logs_v1',JSON.stringify({'2026-11-02':{miles:4,secs:2400,type:'easy'}}))}"
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=T0); pg.add_init_script(init); pg.goto(URL); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    return ctx, pg, errs
def run_tab(pg): pg.click('.tabbar-btn[data-tab="running"]'); pg.wait_for_timeout(400)
def day(pg, k): return pg.query_selector('#dayNavRun .dn-day[data-k="%s"]' % k)
def checked(pg, k): return pg.evaluate("k=>{const d=document.querySelector('#dayNavRun .dn-day[data-k=\"'+k+'\"]');return !!d&&d.classList.contains('has')&&!!d.querySelector('.dn-mark svg')}", k)
def week_mi(pg): return round(pg.evaluate("runWeekStats(_logWeekOff).miles"), 2)
def shown_mi(pg):
    t = pg.evaluate("(runBaseSum.hidden?runWkTot.innerText:runBaseSum.innerText).replace(/\\s+/g,' ')")
    m = re.search(r'([\d.]+) mi (this week|the week of|,)|: ([\d.]+) mi', t); return float(m.group(1) or m.group(3)) if m else None
def recent(pg): return pg.evaluate("[...document.querySelectorAll('#runTable .run-edit')].map(b=>b.textContent)")
def log(pg, k, miles, mins):
    pg.click('#dayNavRun .dn-day[data-k="%s"]' % k); pg.wait_for_timeout(200)
    btn = pg.query_selector('#runTodayCard .run-log-big, #runTodayCard .today-start')
    check('%s: one clear Log a run button for the picked day' % k, btn is not None and len(pg.query_selector_all('#runTodayCard button')) == 1, pg.inner_text('#runTodayCard'))
    btn.click(); pg.wait_for_timeout(200)
    check('%s: the sheet opens with the Day picker on that day' % k, pg.is_visible('#runLogSheet') and pg.input_value('#rlDate') == k, pg.input_value('#rlDate'))
    pg.fill('#rlDist', str(miles)); pg.fill('#rlMin', str(mins)); pg.click('#runLogSheet button[onclick="saveQuickRun()"]'); pg.wait_for_timeout(300)
def bad(t): return re.search(r'[‐-―−!]| - |NaN|undefined', t)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = user(b)
    run_tab(pg)
    pg.screenshot(path=os.path.join(OUT, 'after-run-tab-top.png'))
    check('one day strip on the Run tab, the old lower strip is gone', len(pg.query_selector_all('#tab-running .dn-days, #runHome .dn-days, #dayNavRun .dn-days')) == 1 and not pg.query_selector('#runWeek') and not pg.query_selector('#tab-running .pw-strip'))
    check('the tab has one This week heading at most', pg.evaluate("[...document.querySelectorAll('#runHome .today-label')].filter(e=>/This week/.test(e.textContent)).length") == 0)
    check('today is highlighted and picked', pg.evaluate("(()=>{const d=document.querySelector('#dayNavRun .dn-day[data-k=\"2026-11-19\"]');return d.classList.contains('today')&&d.classList.contains('picked')})()"))
    check('Friday to Sunday cannot be tapped', all(day(pg, k).is_disabled() for k in ['2026-11-20', '2026-11-21', '2026-11-22']))
    pg.evaluate("setLogDay('2026-11-21','run')"); pg.wait_for_timeout(100)
    check('a future day picked another way is refused, today stays', pg.evaluate("logDay()") == '2026-11-19' and 'not happened' in pg.inner_text('#dayNavRun'))
    mi = week_mi(pg)
    for k, nm in [('2026-11-16', 'Nov 16'), ('2026-11-17', 'Nov 17'), ('2026-11-18', 'Nov 18')]:
        log(pg, k, 3, 30)
        check('%s: the run is saved on that day' % k, pg.evaluate(RUNS).get(k, {}).get('miles') == 3)
        check('%s: back on the Run tab with that day still picked' % k, pg.evaluate("document.body.dataset.tab") == 'running' and pg.evaluate("logDay()") == k and 'picked' in day(pg, k).get_attribute('class'))
        check('%s: the new run shows on the picked day' % k, '3 mi' in pg.inner_text('#runTodayCard') and 'Edit this run' in pg.inner_text('#runTodayCard'), pg.inner_text('#runTodayCard'))
        check('%s: a check mark on the strip' % k, checked(pg, k))
        check('%s: weekly distance went up by 3' % k, week_mi(pg) == mi + 3 and shown_mi(pg) == mi + 3, [week_mi(pg), shown_mi(pg)])
        check('%s: Recent runs lists it with its date' % k, nm in recent(pg), recent(pg))
        mi += 3
    pg.reload(); pg.wait_for_timeout(1500); pg.evaluate("document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"); run_tab(pg)
    check('after reload all three runs persist with checks', all(checked(pg, k) for k in ['2026-11-16', '2026-11-17', '2026-11-18']) and week_mi(pg) == 9 and shown_mi(pg) == 9)
    check('after reload Recent runs lists all three', all(n in recent(pg) for n in ['Nov 16', 'Nov 17', 'Nov 18']))
    # Edit Tuesday from the picked day, then delete Wednesday from Recent runs.
    day(pg, '2026-11-17').click(); pg.wait_for_timeout(200)
    pg.click('#runTodayCard .today-secondary'); pg.wait_for_timeout(200)
    check('edit opens Tuesday with its run', pg.input_value('#rlDate') == '2026-11-17' and pg.input_value('#rlDist') == '3' and 'Edit run' in pg.inner_text('#runLogTitle'))
    pg.fill('#rlDist', '5'); pg.click('#runLogSheet button[onclick="saveQuickRun()"]'); pg.wait_for_timeout(300)
    check('the edit saves and weekly distance updates to 11', pg.evaluate(RUNS)['2026-11-17']['miles'] == 5 and week_mi(pg) == 11 and shown_mi(pg) == 11)
    pg.click('#runTable .run-edit[aria-label*="Nov 18"]'); pg.wait_for_timeout(200)
    check('a recent run opens to edit or delete, with Cancel as the way back', pg.is_visible('#rlDel') and pg.is_visible('#runLogSheet button[onclick="closeRunLog()"]'))
    pg.click('#runLogSheet button[onclick="closeRunLog()"]'); pg.wait_for_timeout(150)
    check('Cancel goes back with nothing changed', pg.is_hidden('#runLogSheet') and pg.evaluate(RUNS)['2026-11-18']['miles'] == 3)
    pg.click('#runTable .run-edit[aria-label*="Nov 18"]'); pg.wait_for_timeout(200)
    pg.click('#rlDel'); pg.wait_for_timeout(300)
    check('delete removes Wednesday, its check and 3 miles', '2026-11-18' not in pg.evaluate(RUNS) and not checked(pg, '2026-11-18') and week_mi(pg) == 8 and shown_mi(pg) == 8 and 'Nov 18' not in recent(pg))
    pg.click('#swapToast .swap-undo'); pg.wait_for_timeout(300)
    check('Undo brings it back', '2026-11-18' in pg.evaluate(RUNS) and week_mi(pg) == 11 and checked(pg, '2026-11-18'))
    # Step back one week, log there, come back.
    pg.click('#dayNavRun .dn-arr[aria-label="Earlier week"]'); pg.wait_for_timeout(200)
    check('the strip steps back to the week of Nov 9', day(pg, '2026-11-09') is not None and not day(pg, '2026-11-12').is_disabled())
    check('weekly distance and Recent runs follow that week', week_mi(pg) == 0 and 'Week of Nov 9' in pg.inner_text('#runWkTot') and 'Nov 16' not in recent(pg) and 'Nov 2' in recent(pg), [pg.inner_text('#runWkTot'), recent(pg)])
    log(pg, '2026-11-12', 4, 40)
    check('the run lands on Thursday Nov 12 with a check, that week shows 4 mi', pg.evaluate(RUNS)['2026-11-12']['miles'] == 4 and checked(pg, '2026-11-12') and week_mi(pg) == 4 and shown_mi(pg) == 4)
    check('the chart ends on the picked week', 'to Nov 9' in pg.evaluate("document.getElementById('runDistChart').textContent"))
    pg.click('#dayNavRun .dn-arr[aria-label="Earlier week"]'); pg.wait_for_timeout(100)
    for i in range(6): pg.click('#dayNavRun .dn-arr[aria-label="Earlier week"]') if pg.is_enabled('#dayNavRun .dn-arr[aria-label="Earlier week"]') else None
    check('the strip goes back six weeks and no further', pg.is_disabled('#dayNavRun .dn-arr[aria-label="Earlier week"]') and pg.evaluate("_logWeekOff") == -6, pg.evaluate("_logWeekOff"))
    for i in range(7): pg.click('#dayNavRun .dn-arr[aria-label="Later week"]') if pg.is_enabled('#dayNavRun .dn-arr[aria-label="Later week"]') else None
    pg.wait_for_timeout(100); day(pg, '2026-11-19').click(); pg.wait_for_timeout(200)
    check('back in this week, today picked, distance 11', pg.evaluate("logDay()") == '2026-11-19' and week_mi(pg) == 11 and pg.is_disabled('#dayNavRun .dn-arr[aria-label="Later week"]'))
    # Today still logs.
    log(pg, '2026-11-19', 2.5, 25)
    check('today logs, with a check, week 13.5 mi', pg.evaluate(RUNS)['2026-11-19']['miles'] == 2.5 and checked(pg, '2026-11-19') and week_mi(pg) == 13.5 and shown_mi(pg) == 13.5)
    check('today\'s card shows the run', 'Edit today' in pg.inner_text('#runTodayCard'))
    t = pg.inner_text('#tab-running')
    check('no dashes, exclamation marks, NaN or undefined on the Run tab', not bad(t), bad(t) and bad(t).group(0))
    check('tap targets on the strip are 44 px or more', pg.evaluate("[...document.querySelectorAll('#dayNavRun button')].every(b=>{const r=b.getBoundingClientRect();return r.height>=44})"))
    pg.screenshot(path=os.path.join(OUT, 'after-run-tab-logged.png'))
    pg.screenshot(path=os.path.join(OUT, 'after-run-tab-full.png'), full_page=True)
    check('no page errors', not errs, errs[:2]); ctx.close(); b.close()
sys.exit(1 if done() else 0)
