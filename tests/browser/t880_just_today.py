"""8.80 Just today swaps. As a user on upper lower at 390: open the swap sheet on a quad lift, find a lift by search,
tap it and tap Just today. The lift changes for this week only, shows on the training page, survives a reload, and
Keep it is not used. Done for a lift from the Legs list and for a lift found outside it (T Bar Row). Next week the
plan lift is back. Undo puts the old lift back."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
def setup(pg):
    pg.evaluate("setSplit('upper-lower')"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'training')
def just_today(pg, ex, name):
    pg.evaluate("(id)=>openSwapSheet(id)", ex); pg.wait_for_timeout(150)
    pg.fill('#swapFind', name); pg.wait_for_timeout(150)
    row = pg.query_selector('#swapFindRes .swap-row[data-name="%s"]' % name)
    if not row: pg.evaluate("closeSwapSheet()"); return False
    row.click(); pg.wait_for_timeout(200)
    pg.click('#swapSheetChoice .today-start'); pg.wait_for_timeout(300)   # Just today
    return True
def shown(pg, name):
    return pg.evaluate("(n)=>[...document.querySelectorAll('.lift-name')].some(e=>e.textContent.trim().startsWith(n))", name)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844)
    setup(pg)
    q = pg.evaluate("splitDayIds().flatMap(d=>splitDayExercises(d)).filter(Boolean).find(e=>e.muscle==='quads').id")
    orig = pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", q)
    inlist = pg.evaluate("(id)=>{const o=swapOptions(EX_BY_ID[id]);return o.curated.find(n=>n!==activeVariant(EX_BY_ID[id]))}", q)
    for name, label in [(inlist, 'a lift from the Legs list'), ('T Bar Row', 'a lift found outside the group')]:
        found = just_today(pg, q, name)
        check('search finds %s (%s)' % (name, label), found)
        if not found: continue
        check('Just today with %s: the lift is now %s' % (label, name), pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", q) == name,
              pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", q))
        check('Just today with %s: the lift row reads %s' % (label, name), shown(pg, name))
        check('Just today with %s: Keep it was not used' % label, pg.evaluate("(id)=>variantChoice[id]===undefined", q))
        pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'training')
        check('Just today with %s: still %s after a reload' % (label, name), pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", q) == name)
        nxt = pg.evaluate("(id)=>{const w=currentTrainWeek;currentTrainWeek=w+1;const v=activeVariant(EX_BY_ID[id]);currentTrainWeek=w;return v}", q)
        check('Just today with %s: next week is back to %s' % (label, orig), nxt == orig, nxt)
    # Undo puts the plan lift back.
    just_today(pg, q, inlist)
    pg.click('#swapToast .swap-undo'); pg.wait_for_timeout(200)
    check('Undo after Just today brings back the lift before it', pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", q) == 'T Bar Row')
    check('no page errors', not errs, errs[:2])
    ctx.close(); b.close()
done()
