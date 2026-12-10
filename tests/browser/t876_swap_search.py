"""8.76 Search or add your own lift, at the top of the swap sheet. As a user at 390 and 320 px on a chest lift: the box is
the first thing under the title. Typing filters every option; clearing brings the list back. Picking a result asks the
usual Swap to question. A name not in the list adds as your own, closes the sheet, renames the lift and survives a reload.
Typed markup shows as text."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
PICK = """() => { const a = splitDayIds().flatMap(d => splitDayExercises(d)).filter(Boolean);
  return a.filter(e => /bench|chest|press/i.test(e.name) && swapOptions(e).curated.concat(swapOptions(e).more).some(n => /incline/i.test(n)))[0].id; }"""
NAMES = "[...document.querySelectorAll('#swapFindRes .swap-row-name')].map(x=>x.textContent)"
def vis(pg, sel): return pg.evaluate("(s)=>{const e=document.querySelector(s);return !!e&&!!e.offsetParent}", sel)
def open_sheet(pg, ex): go(pg, 'training'); pg.evaluate("(id)=>openSwapSheet(id)", ex); pg.wait_for_timeout(300)
with sync_playwright() as p:
    b = p.chromium.launch()
    for W in [390, 320]:
        ctx, pg, errs = page(b, W, 844)
        pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
        ex = pg.evaluate(PICK); open_sheet(pg, ex)
        first = pg.evaluate("[...document.querySelectorAll('#swapSheet .swap-sheet > *')].filter(e=>e.offsetParent&&!e.classList.contains('settings-modal-title')&&!e.classList.contains('swap-sheet-now'))[0]?.outerHTML.slice(0,200)")
        check('%d: the search box is the first thing under the title' % W, 'id="swapFind"' in (first or ''), first)
        r = pg.evaluate("(()=>{const r=document.getElementById('swapFind').getBoundingClientRect(),c=document.querySelector('#swapSheet .swap-sheet').getBoundingClientRect();return [r.height,r.left>=c.left,r.right<=c.right]})()")
        check('%d: the box is 44 px tall and fits the sheet' % W, r[0] >= 44 and r[1] and r[2], r)
        check('%d: it says what it does' % W, pg.get_attribute('#swapFind', 'placeholder') == 'Search or add your own lift')
        pg.fill('#swapFind', 'incline'); pg.wait_for_timeout(150)
        n = pg.evaluate(NAMES)
        check('%d: typing filters to matching lifts only' % W, n and all('incline' in x.lower() for x in n), n)
        check('%d: the usual list steps aside while searching' % W, not vis(pg, '#swapSheetTop') and not vis(pg, '#swapSeeAll'))
        pg.fill('#swapFind', ''); pg.wait_for_timeout(150)
        # 8.89 (add-own-lift, asked for): the add row is now always at the top and reads Add "<typed>" as your own lift; it saves in one tap, and Set its muscle group, equipment or how you log it opens the details form.
        check('%d: clearing brings the list back, with only Create your own lift above it' % W, vis(pg, '#swapSeeAll') and pg.inner_text('#swapFindRes') == 'Create your own lift')
        pg.fill('#swapFind', 'incline'); pg.wait_for_timeout(150)
        pick = pg.evaluate(NAMES)[0]
        pg.click('#swapFindRes .swap-row:not([disabled])'); pg.wait_for_timeout(200)
        check('%d: picking a result asks Swap to it' % W, vis(pg, '#swapSheetChoice') and pick in pg.inner_text('#swapSheetChoice'), pick)
        pg.fill('#swapFind', '<b>x</b>'); pg.wait_for_timeout(150)
        check('%d: typed markup shows as text' % W, pg.evaluate("!document.querySelector('#swapFindRes b')") and '<b>x</b>' in pg.inner_text('#swapFindAdd'))
        own = 'Landmine Press %d' % W
        pg.fill('#swapFind', own); pg.wait_for_timeout(150)
        check('%d: a new name with no match offers to add it (8.89 wording)' % W, pg.inner_text('#swapFindAdd') == 'Add "%s" as your own lift' % own)
        check('%d: and it is the first row' % W, pg.evaluate("document.querySelector('#swapFindRes').firstElementChild.id") == 'swapFindAdd')
        pg.click('#swapFindAdd'); pg.wait_for_timeout(400)
        check('%d: adding closes the sheet and renames the lift' % W, not vis(pg, '#swapSheet .swap-sheet') and pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", ex) == own)
        pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
        check('%d: your own lift survives a reload' % W, pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", ex) == own)
        open_sheet(pg, ex)
        check('%d: reopened, the box is empty and the list is back' % W, pg.input_value('#swapFind') == '' and vis(pg, '#swapSeeAll'))
        pg.click('#swapSeeAll'); pg.wait_for_timeout(200)
        check('%d: no second Add your own in the list' % W, not vis(pg, '#swapSheetAll .variant-custom'))
        pg.fill('#swapFind', 'pres'); pg.screenshot(path=shot('876-swap-search-%d.png' % W))
        check('%d: no sideways scroll, no page errors' % W, pg.evaluate("document.documentElement.scrollWidth<=innerWidth") and not errs, errs[:2])
        ctx.close()
    b.close()
done()
