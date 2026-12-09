"""8.84 runs on the share. A run on a planned workout day with no lifts shows Roundup and share on Today and on the
Run tab, and it opens the roundup for that day. A run counts as one win: a run only day reads 1 WIN TODAY, not DONE,
and a run plus lifts day adds one to the lift wins. The run line shows pace next to distance and time (per mile, or
per km). A run on a past day shares from the Run tab. With no run, nothing new shows. The image stays inside the safe
zone, a long run line shrinks instead of being cut, and no dash or exclamation mark is drawn."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
REC = r"""window._ft=[];const _f=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t,x,y){if(this.canvas.id==='storyCanvas')window._ft.push([String(t),x,y,this.textAlign,this.measureText(String(t)).width]);return _f.apply(this,arguments)};"""
def run(pg, k, mi, secs):
    pg.evaluate("([k,m,s])=>{runLogs[k]={miles:m,secs:s,type:'easy'};persistRunLogs();renderToday();renderRunHome()}", [k, mi, secs]); pg.wait_for_timeout(300)
def story(pg):
    pg.click('#finShareBtn'); pg.wait_for_timeout(300)
    out = {}
    for st in ['bold', 'clean', 'lifts']:
        pg.evaluate("window._ft=[]"); pg.evaluate("s=>{RD.style=s;storyPaint()}", st); pg.wait_for_function("RD.ready&&!!RD.blob", timeout=8000)
        out[st] = pg.evaluate("window._ft")
    pg.evaluate("storyClose();finClose(false)"); pg.wait_for_timeout(200)
    return out
def drawn_ok(tag, ft):
    for st, f in ft.items():
        txt = [x[0] for x in f]
        check('%s %s: no dash, exclamation mark, NaN or undefined' % (tag, st), not any(re.search(r'NaN|undefined|[‐-―!]| - ', t) for t in txt), txt)
        check('%s %s: inside the safe zone' % (tag, st), all(250 < x[2] < 1670 for x in f))
        edge = [x[1] + x[4] if x[3] != 'right' else x[1] for x in f if 'per ' in x[0]]
        check('%s %s: the run line is inside the card' % (tag, st), edge and max(edge) <= 991, edge)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844, init=INIT + REC)
    T = pg.evaluate("todayKey()")
    check('today is a planned workout day with no lifts logged', pg.evaluate("activeSplit().week[3]") == 'upper-b' and pg.evaluate("liftSetsOn(todayKey())") == 0)
    go(pg, 'today')
    check('no run: no new button on Today', not pg.query_selector('#todayB .run-roundup'))
    go(pg, 'running')
    check('no run: no new button on the Run tab', not pg.query_selector('#runTodayCard .run-roundup'))
    # Gap 1 and 2 and 3: a run only day.
    run(pg, T, 3.1, 1680)
    go(pg, 'today')
    btn = pg.query_selector('#todayB .run-roundup')
    check('run only: Today shows Roundup and share', btn and btn.inner_text().strip() == 'Roundup and share')
    go(pg, 'running')
    btn = pg.query_selector('#runTodayCard .run-roundup')
    check('run only: the Run tab shows Roundup and share', btn and btn.inner_text().strip() == 'Roundup and share')
    btn.click(); pg.wait_for_timeout(500)
    check('run only: it opens the roundup for today with the run', pg.evaluate("FIN.rd.run&&FIN.rd.dates.join()") == T)
    check('run only: the chip reads 1 WIN TODAY', pg.evaluate("storyChip(FIN.rd)") == '1 WIN TODAY')
    row = pg.evaluate("storyRows(FIN.rd).filter(r=>r.n==='Run')[0].v")
    check('run only: the run line shows pace next to distance and time', row == '3.1 mi, 28 min, 9:02 per mile', row)
    ft = story(pg)
    check('run only: the drawn chip reads 1 WIN TODAY', all('1 WIN TODAY' in [x[0].upper() for x in f] for f in ft.values()))
    drawn_ok('run only', ft)
    go(pg, 'today')
    pg.click('#todayB .run-roundup'); pg.wait_for_timeout(500)
    check('run only: the Today button opens the same roundup', pg.evaluate("FIN.rd.run&&FIN.rd.dates.join()") == T)
    pg.evaluate("finClose(false)"); pg.wait_for_timeout(200)
    # A long run: the line shrinks and stays whole.
    run(pg, T, 13.1, 6740)
    pg.evaluate("restRoundup(todayKey())"); pg.wait_for_timeout(500)
    ft = story(pg)
    check('long run: the whole line is drawn', all(any(x[0] == '13.1 mi, 112 min, 8:35 per mile' for x in f) for f in ft.values()))
    drawn_ok('long run', ft)
    # km.
    pg.evaluate("setRunUnits('km')"); pg.evaluate("restRoundup(todayKey())"); pg.wait_for_timeout(400)
    row = pg.evaluate("storyRows(FIN.rd).filter(r=>r.n==='Run')[0].v")
    check('km: pace reads per km', row.endswith(' per km') and ' km, ' in row, row)
    pg.evaluate("finClose(false);setRunUnits('mi')"); pg.wait_for_timeout(200)
    # A run plus lifts: the run adds one win; Today keeps its lift flow, no run button.
    run(pg, T, 3.1, 1680)
    pg.evaluate("""()=>{const ex=splitDayExercises('upper-b')[0];(sessions[ex.id]=sessions[ex.id]||[]).push({d:todayKey(),week:currentTrainWeek,day:'upper-b',weight:135,s1:{w:135,r:5}});renderToday();}""")
    go(pg, 'today')
    check('run plus lifts: no run button on Today', not pg.query_selector('#todayB .run-roundup'))
    pg.evaluate("restRoundup(todayKey())"); pg.wait_for_timeout(500)
    lw = pg.evaluate("FIN.rd.lifts.filter(l=>l.tag).length")
    n = lw + 1
    check('run plus lifts: the run adds one win', pg.evaluate("storyChip(FIN.rd)") == ('%d WIN%s TODAY' % (n, '' if n == 1 else 'S')), [lw, pg.evaluate("storyChip(FIN.rd)")])
    check('run plus lifts: both rows, the run with pace', [r['n'] for r in pg.evaluate("storyRows(FIN.rd)")][-1] == 'Run' and 'per mile' in pg.evaluate("storyRows(FIN.rd).pop().v"))
    drawn_ok('run plus lifts', story(pg))
    # A run on a past day (Tuesday, Lower): shared from the Run tab.
    P = '2026-11-17'
    check('Tuesday is a planned workout day', pg.evaluate("activeSplit().week[1]") != 'rest' and pg.evaluate("k=>liftSetsOn(k)", P) == 0)
    run(pg, P, 5, 2700)
    go(pg, 'running'); pg.evaluate("k=>setLogDay(k,'run')", P); pg.wait_for_timeout(300)
    btn = pg.query_selector('#runTodayCard .run-roundup')
    check('past day: the Run tab shows Roundup and share', bool(btn))
    btn.click(); pg.wait_for_timeout(500)
    check('past day: the roundup is for that day', pg.evaluate("FIN.rd.dates.join()") == P and pg.evaluate("storyChip(FIN.rd)") == '1 WIN TODAY')
    check('past day: pace on the line', pg.evaluate("storyRows(FIN.rd).filter(r=>r.n==='Run')[0].v") == '5 mi, 45 min, 9:00 per mile')
    pg.evaluate("finClose(false)")
    pg.reload(); pg.wait_for_timeout(1500)
    check('the runs survive a reload', pg.evaluate("[runLogs['%s'].miles, runLogs['%s'].miles]" % (T, P)) == [3.1, 5])
    check('no page errors', not errs, errs[:2])
    ctx.close()
    # A rest day keeps its one button.
    ctx, pg, errs = page(b, 390, 844)
    pg.evaluate("runLogs['2026-11-18']={miles:3,secs:1600,type:'easy'};_selSlot=2;renderToday()"); go(pg, 'today')
    check('rest day: the rest card keeps one Roundup and share', pg.evaluate("[...document.querySelectorAll('#todayB button')].filter(b=>b.textContent==='Roundup and share'&&b.offsetParent).length") == 1)
    check('rest day: no page errors', not errs, errs[:2])
    ctx.close()
    b.close()
sys.exit(1 if done() else 0)
