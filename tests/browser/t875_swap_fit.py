"""8.75 The swap sheet fits the phone. As a user at 390 and 320 px: open Swap this exercise on a chest lift and tap See
all options. Every option row, star and hide button sits inside the sheet, Already in notes included; star and hide are
at least 44 px; names start at the left. Tapping a star still favorites that option."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
PICK = """() => { const all = splitDayIds().flatMap(d => splitDayExercises(d)).filter(Boolean);
  const H = e => { try { return variantChipsHTML(e) || ''; } catch (x) { return ''; } };
  const ok = all.filter(e => /variant-fav/.test(H(e)) && /chest|bench|press/i.test(e.name));
  return ok[0].id; }"""
MEASURE = """() => { const box = document.querySelector('#swapSheet .swap-sheet').getBoundingClientRect(), bad = [], small = [], center = [];
  let dups = 0;
  document.querySelectorAll('#swapSheetAll .variant-chip, #swapSheetAll .variant-fav, #swapSheetAll .variant-hide, #swapSheetAll .swap-dup').forEach(el => {
    if (!el.offsetParent) return; const r = el.getBoundingClientRect();
    if (el.classList.contains('swap-dup')) dups++;
    if (r.left < box.left - 0.5 || r.right > box.right + 0.5) bad.push(el.className + ' ' + el.textContent.trim().slice(0, 30) + ' ' + Math.round(r.right) + '>' + Math.round(box.right));
    if ((el.classList.contains('variant-fav') || el.classList.contains('variant-hide')) && (r.width < 44 || r.height < 44)) small.push(Math.round(r.width) + 'x' + Math.round(r.height));
  });
  document.querySelectorAll('#swapSheetAll .variant-chip:not(.variant-custom):not(.variant-more-btn)').forEach(c => {
    const n = c.querySelector('.variant-name'); if (n && Math.abs(n.getBoundingClientRect().left - c.getBoundingClientRect().left) > 20) center.push(n.textContent); });
  return { bad, small, center, dups, sw: document.documentElement.scrollWidth, vw: innerWidth }; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for W in [390, 320]:
        ctx, pg, errs = page(b, W, 844)
        pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE)
        ex = pg.evaluate(PICK)
        # Make sure the long Already in note is on screen, as in the report.
        pg.evaluate("() => { alreadyInDay = (e, n) => n !== activeVariant(e) ? 'Chest + Back' : ''; }")
        go(pg, 'training'); pg.evaluate("(id)=>openSwapSheet(id)", ex); pg.wait_for_timeout(300)
        pg.click('#swapSeeAll'); pg.wait_for_timeout(300)
        m = pg.evaluate(MEASURE)
        check('%d: Already in notes are shown' % W, m['dups'] > 0, m)
        check('%d: every row, star and hide sits inside the sheet' % W, not m['bad'], m['bad'][:4])
        check('%d: star and hide are at least 44 px' % W, not m['small'], m['small'][:4])
        check('%d: names start at the left' % W, not m['center'], m['center'][:4])
        check('%d: no sideways scroll' % W, m['sw'] <= m['vw'], m)
        pg.evaluate("document.querySelector('#swapSheetAll .variant-opt').scrollIntoView({block:'start'})"); pg.screenshot(path=shot('875-swap-%d.png' % W), full_page=False)
        st = pg.query_selector('#swapSheetAll .variant-fav')
        name = st.get_attribute('data-name'); st.click(); pg.wait_for_timeout(200)
        check('%d: the star still favorites that option' % W, pg.evaluate("(n)=>isFavName(n)", name), name)
        check('%d: no page errors' % W, not errs, errs[:2])
        ctx.close()
    b.close()
done()
