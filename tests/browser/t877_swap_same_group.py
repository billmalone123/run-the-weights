"""8.77 Every lift of a muscle offers the same swap options in the same order. As a user on three splits: for each muscle
with two or more lifts in the plan, open each lift's swap sheet, tap See all options and More, and read the list. The
lists match name for name and in order. A favorite moves to the top of every list of that muscle alike. Swapping a lift
still works from the list."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
LIFTS = """() => { const by = {}; splitDayIds().flatMap(d => splitDayExercises(d)).filter(Boolean).forEach(e => {
  if (e.custom || logTypeOfName(activeVariant(e)) === 'bodyweight') return; (by[e.muscle] = by[e.muscle] || []).includes(e.id) || by[e.muscle].push(e.id); });
  return Object.fromEntries(Object.entries(by).filter(([m, a]) => a.length > 1)); }"""
def read_list(pg, ex):
    pg.evaluate("(id)=>openSwapSheet(id)", ex); pg.wait_for_timeout(150)
    pg.click('#swapSeeAll'); pg.wait_for_timeout(150)
    more = pg.query_selector('#swapSheetAll .variant-more-btn')
    if more: more.click(); pg.wait_for_timeout(100)
    names = pg.evaluate("[...document.querySelectorAll('#swapSheetAll .variant-chip .variant-name')].filter(e=>e.offsetParent).map(e=>e.textContent)")
    pg.evaluate("closeSwapSheet()"); return names
with sync_playwright() as p:
    b = p.chromium.launch()
    for split in ['upper-lower', 'arnold', 'pplul']:
        ctx, pg, errs = page(b, 390, 844)
        pg.evaluate("(s)=>setSplit(s)", split); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'training')
        groups = pg.evaluate(LIFTS)
        check('%s: the plan has muscles with two or more lifts' % split, len(groups) > 0, groups)
        for m, ids in groups.items():
            lists = [read_list(pg, i) for i in ids]
            check('%s %s: %d lifts show the same list in the same order' % (split, m, len(ids)), all(l == lists[0] for l in lists) and len(lists[0]) > 1,
                  [(i, l[:5], len(l)) for i, l in zip(ids, lists) if l != lists[0]][:2] or lists[0][:5])
        m, ids = next(iter(groups.items()))
        last = read_list(pg, ids[0])[-1]
        pg.evaluate("(n)=>{favEx.push(n);persistFavEx()}", last)
        lists = [read_list(pg, i) for i in ids]
        check('%s %s: a favorite leads every list of that muscle alike' % (split, m), all(l == lists[0] for l in lists) and lists[0][0] == last, [l[:3] for l in lists])
        pg.evaluate("(id)=>openSwapSheet(id)", ids[1]); pg.click('#swapSeeAll'); pg.wait_for_timeout(150)
        pick = pg.evaluate("(()=>{const c=[...document.querySelectorAll('#swapSheetAll .variant-chip:not(.active)')].filter(e=>e.offsetParent&&e.dataset.name)[0];return c.dataset.name})()")
        pg.click('#swapSheetAll .variant-chip[data-name="%s"]' % pick); pg.wait_for_timeout(300)
        check('%s: picking from the list swaps the lift' % split, pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", ids[1]) == pick, pick)
        check('%s: no page errors' % split, not errs, errs[:2])
        ctx.close()
    b.close()
done()
