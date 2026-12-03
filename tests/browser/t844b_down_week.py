"""8.44 item 2b: Down week card on Today, once per easy plan week (4, 8, 12), and a line on the Lift screen until Got it. Dismissal survives a reload and a backup restore. The Current week picker to an easy week shows it. Week 9 shows nothing. The finish card on a down week."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
SEEDJS = """(a) => {
  setSplit('upper-lower');
  const ids = [];
  activeSplit().week.forEach(d => { if (d !== 'rest' && !(SPLIT_DAYS[d] || {}).rest) splitDayExercises(d).forEach(ex => { if (ids.indexOf(ex.id) === -1) ids.push(ex.id); }); });
  const s = {};
  ids.forEach((id) => {
    s[id] = [];
    for (let w = 0; w < a.cur; w++) {
      const dd = new Date(2026, 10, 17 - (a.cur - w) * 7), wt = 60 + w * 3;
      const d = dd.getFullYear() + '-' + String(dd.getMonth() + 1).padStart(2, '0') + '-' + String(dd.getDate()).padStart(2, '0');
      s[id].push({ d, week: w, weight: wt, reps: 8, s1: { w: wt, r: 8 }, s2: { w: wt, r: 8 }, failure: null, variant: activeVariant(EX_BY_ID[id]) });
    }
  });
  localStorage.setItem('monk_sessions_v1', JSON.stringify(s));
  localStorage.setItem('monk_mode_train_week_v1', String(a.cur));
}"""
CARD = "getComputedStyle(todayDown).display!=='none'"
LINE = "!!document.querySelector('#planActive .pa-down')"
BODY = 'Weights are about 15 percent lighter this week on purpose. Slow it down, use the full range, and feel the muscle working on every rep. Stop each set with a few reps left. Normal weights come back next week.'
def load(b, cur, w=390):
    ctx, pg, errs = page(b, w=w, h=844, seed=False)
    pg.evaluate(SEEDJS, {'cur': cur}); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("setRunning(true);document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    go(pg, 'today')
    return ctx, pg, errs
with sync_playwright() as p:
    b = p.chromium.launch()
    for cur in range(0, 10):
        ctx, pg, errs = load(b, cur)
        wk = pg.evaluate("currentTrainWeek")
        want = (wk + 1) in (4, 8, 12)
        check('week %d: card %s' % (wk + 1, 'shows' if want else 'hidden'), pg.evaluate(CARD) == want, [cur, wk])
        if cur == 7:
            check('card copy reads as written', pg.evaluate("[todayDownH.textContent, todayDown.querySelector('.tb-move-p').textContent, todayDownOk.textContent]") == ['Down week', BODY, 'Got it'])
            txt = pg.evaluate("todayDown.innerText")
            check('no dashes or exclamation marks', not re.search('[-–—!]', txt), txt)
            check('the card sits at the top of Today', pg.evaluate("todayB.firstElementChild.id") == 'todayDown')
            r = pg.evaluate("(()=>{const r=todayDownOk.getBoundingClientRect();return [r.width,r.height]})()")
            check('Got it is 44 px or larger', r[0] >= 44 and r[1] >= 44, r)
            go(pg, 'training'); pg.wait_for_timeout(500)
            check('Lift screen shows the down week line with no button', pg.evaluate(LINE) and pg.evaluate("!document.querySelector('#planActive .pa-down button')"))
            go(pg, 'today'); pg.click('#todayDownOk'); pg.wait_for_timeout(300)
            check('Got it hides the card', not pg.evaluate(CARD))
            go(pg, 'training'); pg.wait_for_timeout(500)
            check('after Got it the Lift line is gone and the Easy week tag stays', not pg.evaluate(LINE) and pg.evaluate("document.querySelectorAll('#planActive .ew-tag').length") > 0)
            pg.reload(); pg.wait_for_timeout(1500); go(pg, 'today')
            check('dismissal survives a reload', not pg.evaluate(CARD))
            # backup then restore into a fresh browser
            bk = pg.evaluate("(()=>{let out=null;const o=URL.createObjectURL,a=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){};URL.createObjectURL=function(bl){out=bl;return 'blob:x'};exportData();URL.createObjectURL=o;HTMLAnchorElement.prototype.click=a;return out?out.text():null})()")
            check('backup carries the dismissal', bk and json.loads(bk).get('downWeek') == ['0|7'], bk and json.loads(bk).get('downWeek'))
            ctx.close()
            ctx, pg, errs = load(b, 7)
            check('a fresh browser with the same data shows the card', pg.evaluate(CARD))
            pg.on('dialog', lambda d: d.accept())
            pg.set_input_files('input[type=file][accept*=json]', files=[{'name': 'b.json', 'mimeType': 'application/json', 'buffer': bk.encode()}]); pg.wait_for_timeout(1500)
            pg.reload(); pg.wait_for_timeout(1500)
            pg.evaluate("setRunning(true);document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
            go(pg, 'today')
            check('a restored backup does not show it again for a dismissed week', pg.evaluate("currentTrainWeek") == 7 and not pg.evaluate(CARD), [pg.evaluate("currentTrainWeek"), pg.evaluate("localStorage.getItem('monk_down_week_v1')")])
        check('week %d: no page errors' % (wk + 1), not errs, errs)
        ctx.close()
    # The picker: week 9 is current, pick week 8 (easy).
    ctx, pg, errs = load(b, 8)
    check('week 9: no card', not pg.evaluate(CARD))
    pg.evaluate("setCurrentWeek(8)"); pg.wait_for_timeout(300); go(pg, 'today')
    check('week 12 of a longer plan counts as a down week, 11 and 13 do not', pg.evaluate("[10,11,12].map(w=>{const c=currentTrainWeek;currentTrainWeek=w;const r=downWeekOpen();currentTrainWeek=c;return r})") == [False, True, False])
    check('picker to week 8 shows the card', pg.evaluate("currentTrainWeek") == 7 and pg.evaluate(CARD))
    # Finish card on a down week.
    m = pg.evaluate("finPick({sets: 6, vol: 4000, items: [], mins: 30})")
    check('finish card on a down week: Down week done', m['head'] == 'Down week done.' and m['sub'] == 'Normal weights return next week.', m)
    hd = pg.evaluate("rdBuild({items:[{id:'flat-bb-bench',name:'Bench',sets:[{w:100,r:5},{w:100,r:5}],others:[]}]}).head")
    check('8.59 roundup on a down week keeps the pounds moved headline', hd == {'v': '1,000', 'l': pg.evaluate("wLbs()") + ' moved'}, hd)
    pg.evaluate("setCurrentWeek(9)")
    m = pg.evaluate("finPick({sets: 6, vol: 4000, items: [], mins: 30})")
    check('finish card on week 9 is not the down week line', m['k'] != 'g', m)
    check('no page errors', not errs, errs)
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
