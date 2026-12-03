"""Part D: week strip check marks, as a user, at 390 on all four splits.
A day on the strip at the top of Today shows a check exactly when it is finished (DONE, or Finish for today),
and a partial mark when it has sets but is not finished. Every tap updates it at once: DONE, Finish, Undo,
Reopen, DONE again. A reopened day has no check until DONE again. The rule holds for a workout done on a rest
day (off plan) and for a past day of this week."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
#  The first rest day of the week on or after Thursday (the clock's day), as an index from Monday.
SPLITS = [('full-body', 3, 3), ('upper-lower', 4, 5), ('pplul', 5, 5), ('arnold', 6, 3)]
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
CELLS = """(()=>[...document.querySelectorAll('#tbStrip .wg-day')].map(c=>{const s=['done','part','short','rest','open'].find(x=>c.classList.contains(x));
  return s+(c.querySelector('.wg-mark svg')?'+check':'')+':'+c.querySelector('.wg-title').innerText}))()"""
def cells(pg):
    go(pg, 'today'); return pg.evaluate(CELLS)
def state(pg, i): return cells(pg)[i].split(':')[0].split('+')[0]
def others_checked(pg, i, before):
    """Cells other than i whose check changed from the start of the scenario."""
    c = cells(pg); return [(j, before[j], c[j]) for j in range(7) if j != i and ('check' in c[j]) != ('check' in before[j])]
def log_all(pg):
    """Tap each lift in turn and log one set, as a user working down the list."""
    names = pg.evaluate("paList(PA.day).map(x=>activeVariant(x))")
    for nm in names:
        pg.evaluate("(n)=>{const b=[...document.querySelectorAll('.pa-lift-done')].find(x=>x.querySelector('b').textContent===n);if(b)b.click()}", nm); pg.wait_for_timeout(120)
        if not pg.evaluate("PA.wLb>0") and pg.evaluate("!!document.getElementById('paW')"): pg.fill('#paW', '50'); pg.dispatch_event('#paW', 'change')
        if not pg.evaluate("!!document.getElementById('paLogBtn')"): print('NOLOG', nm, pg.evaluate("[PA.day,PA.ex,document.body.dataset.tab,document.getElementById('planActive').hidden,_planRestSlot,(document.getElementById('planActive').innerText||'').slice(0,120)]")); return
        pg.click('#paLogBtn'); pg.wait_for_timeout(200)
with sync_playwright() as p:
    b = p.chromium.launch()
    for split, n, ri in SPLITS:
        L = '%d day split (%s)' % (n, split)
        ctx, pg, errs = page(b, w=390, h=844)
        pg.evaluate("setSplit('%s')" % split); pg.reload(); pg.wait_for_timeout(1300)
        if ri > 3: pg.clock.fast_forward((ri - 3) * 86400000); pg.reload(); pg.wait_for_timeout(1300)
        pg.evaluate(CLOSE)
        try:
            start = cells(pg)
            check(L + ': today (%d) is a rest day, no mark' % ri, start[ri].startswith('rest'), start)
            # ---- Rest day workout, today.
            day = pg.evaluate("wsTodayDay()"); nm = pg.evaluate("(d)=>wsShort(dayWorkoutName(d))", day)
            pg.click('#todayB button:has-text("Start")'); pg.wait_for_timeout(500)
            pg.click('#paLogBtn'); pg.wait_for_timeout(250)
            c = cells(pg)
            check(L + ': one set on a rest day: today shows the workout, partial, no check', c[ri].startswith('part:') and nm in c[ri], c)
            check(L + ': and no other day gains a check', not others_checked(pg, ri, start), others_checked(pg, ri, start))
            go(pg, 'training'); log_all(pg)
            c = cells(pg)
            check(L + ': a set on every lift but no DONE: still partial, no check anywhere', c[ri].startswith('part:') and not others_checked(pg, ri, start), c)
            #  Today counts a day with 70 percent of its lifts logged as done (dayDoneOn, kept as it is) and moves
            #  on, offering Reopen on its Done today line; the strip says partial. The user reopens it and taps DONE.
            go(pg, 'today'); pg.click('#todayB .tb-doneday .tb-reopen'); pg.wait_for_timeout(400)
            check(L + ': Today offered Reopen; still partial on the strip', state(pg, ri) == 'part', cells(pg))
            go(pg, 'training'); pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(300)
            check(L + ': DONE: check at once (strip behind the finish card)', pg.evaluate("(i)=>!!document.querySelectorAll('#tbStrip .wg-day')[i].querySelector('.wg-mark svg')||!!document.querySelectorAll('#weekGlance .wg-day')[i]?.querySelector('.wg-mark svg')", ri))
            pg.evaluate("finClose(true)")
            c = cells(pg)
            check(L + ': after DONE today shows the workout with a check', c[ri] == 'done+check:' + nm, c)
            check(L + ': the day it was planned on gets no check', not others_checked(pg, ri, start), others_checked(pg, ri, start))
            pg.click('#finUndo .swap-undo'); pg.wait_for_timeout(300)
            c = cells(pg)
            check(L + ': Undo: check gone at once, back to partial', c[ri].startswith('part:'), c)
            pg.click('#todayB button:text-is("Finish for today")'); pg.wait_for_timeout(300)
            c = cells(pg)
            check(L + ': Finish for today: check', c[ri] == 'done+check:' + nm, c)
            pg.click('#finUndo .swap-undo'); pg.wait_for_timeout(300)
            check(L + ': Undo after Finish: partial again', state(pg, ri) == 'part')
            go(pg, 'training'); pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(300); pg.evaluate("finClose(true)")
            check(L + ': DONE again: check', state(pg, ri) == 'done', [cells(pg), pg.evaluate("[PA.day, JSON.stringify(finTimes)]")])
            pg.evaluate("finUndoHide()")
            go(pg, 'today'); pg.click('#todayB .tb-reopen'); pg.wait_for_timeout(400)
            c = cells(pg)
            check(L + ': Reopen: no check, partial', c[ri].startswith('part:'), c)
            go(pg, 'training'); pg.click('#paLogBtn'); pg.wait_for_timeout(250)
            check(L + ': a set after Reopen: still no check', state(pg, ri) == 'part')
            go(pg, 'training'); pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(300); pg.evaluate("finClose(true)"); pg.evaluate("finUndoHide()")
            check(L + ': DONE after Reopen: check is back', cells(pg)[ri] == 'done+check:' + nm, cells(pg))
            # ---- The next day: the rest day is a past day of this week.
            pg.clock.fast_forward(86400000); pg.reload(); pg.wait_for_timeout(1500); pg.evaluate(CLOSE)
            c = cells(pg); start2 = c
            check(L + ': next day: the past rest day still shows the workout with a check', c[ri] == 'done+check:' + nm, c)
            pg.click('#tbStrip .wg-day >> nth=%d' % ri); pg.wait_for_timeout(300)
            pg.click('#tbWork button:text-is("Reopen workout")'); pg.wait_for_timeout(500)
            c = cells(pg)
            check(L + ': past day Reopen: check gone at once, partial', c[ri].startswith('part:'), c)
            go(pg, 'today'); pg.click('#tbWork button:text-is("Open in Lift")'); pg.wait_for_timeout(500)
            pg.click('#paLogBtn'); pg.wait_for_timeout(300)
            check(L + ': past day, a set after Reopen: no check', state(pg, ri) == 'part')
            go(pg, 'training'); pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(300)
            pg.evaluate("finClose(true)")
            check(L + ': past day DONE again: check back', cells(pg)[ri] == 'done+check:' + nm, cells(pg))
            pg.click('#finUndo .swap-undo'); pg.wait_for_timeout(300)
            check(L + ': past day Undo: check gone', state(pg, ri) == 'part')
            go(pg, 'training'); pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(300); pg.evaluate("finClose(true)"); pg.evaluate("finUndoHide()")
            check(L + ': past day DONE: check', state(pg, ri) == 'done')
            # ---- A planned past day, partly logged on its own date, shows partial.
            pi = next((i for i in range(ri) if not cells(pg)[i].startswith(('rest', 'done'))), None)
            if pi is not None:
                pg.evaluate("_selSlot=null"); go(pg, 'today'); pg.click('#tbStrip .wg-day >> nth=%d' % pi); pg.wait_for_timeout(300)
                pg.click('#tbWork button:text-is("Log for this day")'); pg.wait_for_timeout(500)
                pg.click('#paLogBtn'); pg.wait_for_timeout(300)
                check(L + ': a planned past day with one set shows partial', state(pg, pi) == 'part', cells(pg))
                go(pg, 'training'); log_all(pg)
                check(L + ': every lift logged on that past day, no DONE: partial, no check', state(pg, pi) == 'part', cells(pg))
                go(pg, 'training'); pg.click('#paDoneBtn, #paFinishBtn'); pg.wait_for_timeout(300); pg.evaluate("finClose(true)"); pg.evaluate("finUndoHide()")
                check(L + ': DONE on that past day: check', state(pg, pi) == 'done', cells(pg))
            check(L + ': future days never show a check', not [x for x in cells(pg)[pg.evaluate("wsToday()") + 1:] if 'check' in x], cells(pg))
        except Exception as ex:
            check(L + ": ran to the end", False, str(ex).replace(chr(10)," ")[:500])
        check(L + ': no page errors', not errs, errs[:2])
        ctx.close()
    b.close()
sys.exit(1 if done() else 0)
