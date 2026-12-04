"""8.79 swap lists by group. As a user on upper lower at 390: a quad lift and a hamstring lift show the same swap list
in the same order (See all options and More read from the sheet), and it holds calves and glutes. A favorite starred in
the sheet leads both lists. Pull Ups stays out of More on a lat lift. The sheet fits at 390 and 320 px. Typing t bar
finds T Bar Row first, from a leg lift, in under 50 ms. In Add exercise, quads and hamstrings list the same Legs group.
Every library lift has exactly one of the six groups. Swapping a quad lift to a back lift changes only that lift: logs
and the day name stay the same."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
def read_list(pg, ex):
    pg.evaluate("(id)=>openSwapSheet(id)", ex); pg.wait_for_timeout(150)
    pg.click('#swapSeeAll'); pg.wait_for_timeout(150)
    top = pg.evaluate("[...document.querySelectorAll('#swapSheetAll .variant-chip .variant-name')].filter(e=>e.offsetParent).map(e=>e.textContent)")
    more = pg.query_selector('#swapSheetAll .variant-more-btn')
    if more: more.click(); pg.wait_for_timeout(100)
    names = pg.evaluate("[...document.querySelectorAll('#swapSheetAll .variant-chip .variant-name')].filter(e=>e.offsetParent).map(e=>e.textContent)")
    pg.evaluate("closeSwapSheet()"); return top, names
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844)
    pg.evaluate("setSplit('upper-lower')"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'training')
    # Every library lift sits in exactly one of the six groups.
    gs = pg.evaluate("""()=>{const G=['chest','back','shoulders','arms','legs','core'],bad=[];EXERCISES.filter(e=>e.day!=='anchor'&&!e.custom).forEach(e=>{if(!G.includes(swapGroupOf(e)))bad.push(e.name+' '+swapGroupOf(e))});return bad}""")
    check('every library lift has one of Chest, Back, Shoulders, Arms, Legs, Core', not gs, gs[:5])
    q, h = pg.evaluate("""()=>{const all=splitDayIds().flatMap(d=>splitDayExercises(d)).filter(Boolean);
      return [all.find(e=>e.muscle==='quads').id, all.find(e=>e.muscle==='hamstrings').id]}""")
    qn, hn = pg.evaluate("([a,b])=>[activeVariant(EX_BY_ID[a]),activeVariant(EX_BY_ID[b])]", [q, h])
    (qt, ql), (ht, hl) = read_list(pg, q), read_list(pg, h)
    strip = lambda l: [n for n in l if n not in (qn, hn)]
    check('a quad lift (%s) and a hamstring lift (%s) show identical lists' % (qn, hn), strip(ql) == strip(hl) and len(ql) > 20, [ql[:6], hl[:6]])
    check('the shown part before More is identical too', strip(qt) == strip(ht), [qt[:6], ht[:6]])
    calves = pg.evaluate("EXERCISES.filter(e=>e.muscle==='calves').map(e=>e.name)")
    glutes = pg.evaluate("EXERCISES.filter(e=>e.muscle==='glutes').map(e=>e.name)")
    check('Legs includes calves and glutes', any(n in ql for n in calves) and any(n in ql for n in glutes), ql[:10])
    check('Legs holds no chest or back lift', 'Flat Barbell Bench Press' not in ql and 'Lat Pulldown Machine' not in ql)
    # A favorite starred from the sheet leads both lists.
    pg.evaluate("(id)=>openSwapSheet(id)", h); pg.click('#swapSeeAll'); pg.wait_for_timeout(150)
    mb = pg.query_selector('#swapSheetAll .variant-more-btn')
    if mb: mb.click(); pg.wait_for_timeout(100)
    fav = calves[0]
    pg.click('#swapSheetAll .variant-fav[data-name="%s"]' % fav); pg.wait_for_timeout(200); pg.evaluate("closeSwapSheet()")
    (qt, ql), (ht, hl) = read_list(pg, q), read_list(pg, h)
    check('a starred calf lift leads the quad list and the hamstring list', qt[0] == fav and ht[0] == fav, [qt[:3], ht[:3]])
    # Pull Ups stays out of More on a lat lift.
    lat = pg.evaluate("splitDayIds().flatMap(d=>splitDayExercises(d)).filter(Boolean).find(e=>e.muscle==='lats').id")
    lt, ll = read_list(pg, lat)
    check('Pull Ups is shown before More on a lat lift', any(n in ('Pull Ups', 'Pull Up') for n in lt), lt[:12])
    # Search from a leg lift finds T Bar Row first, under 50 ms.
    pg.evaluate("(id)=>openSwapSheet(id)", q); pg.wait_for_timeout(150)
    pg.fill('#swapFind', 't bar'); pg.wait_for_timeout(150)
    first = pg.evaluate("(document.querySelector('#swapFindRes .swap-row-name')||{}).textContent")
    check('t bar finds T Bar Row first, from a quad lift', first == 'T Bar Row', first)
    ms = pg.evaluate("()=>{const f=document.getElementById('swapFind');let w=0;for(const v of ['t','t b','t bar','bench','pull','row','curl','squat']){f.value=v;const t=performance.now();swapFindRun();w=Math.max(w,performance.now()-t)}return w}")
    check('every search keystroke takes under 50 ms', ms < 50, ms)
    pg.fill('#swapFind', 'T-Bar'); pg.wait_for_timeout(150)
    check('a dash reads as a space', pg.evaluate("(document.querySelector('#swapFindRes .swap-row-name')||{}).textContent") == 'T Bar Row')
    # Swapping across groups changes only the lift.
    before = pg.evaluate("[localStorage.getItem('monk_sessions_v1'),dayWorkoutName('lower-a'),dayWorkoutName('lower-b')]")
    pg.click('#swapFindRes .swap-row[data-name="T Bar Row"]'); pg.wait_for_timeout(200)
    pg.click('#swapSheetChoice .today-secondary'); pg.wait_for_timeout(300)  # Keep it
    check('the quad lift is now T Bar Row', pg.evaluate("(id)=>activeVariant(EX_BY_ID[id])", q) == 'T Bar Row')
    check('logs and day names did not change', pg.evaluate("[localStorage.getItem('monk_sessions_v1'),dayWorkoutName('lower-a'),dayWorkoutName('lower-b')]") == before)
    check('the lift stays in its day', pg.evaluate("(id)=>splitDayIds().some(d=>splitDayExercises(d).some(e=>e&&e.id===id))", q))
    pg.evaluate("closeSwapSheet&&closeSwapSheet()")
    # Add exercise: a muscle word lists the whole group, the same for quads and hamstrings.
    pg.evaluate("openExSheet('session')"); pg.wait_for_timeout(200)
    rows = {}
    for w in ['quads', 'Hamstrings', 'legs']:
        pg.fill('#exSheetQ', w); pg.wait_for_timeout(200)
        rows[w] = pg.evaluate("[...document.querySelectorAll('#exSheetList .ex-row span:first-child')].map(e=>e.textContent)")
    check('Add exercise: quads, Hamstrings and legs list the same Legs group', rows['quads'] == rows['Hamstrings'] == rows['legs'] and len(rows['quads']) > 50, {k: v[:4] for k, v in rows.items()})
    check('Add exercise: the group list holds calves and glutes', any(n in rows['quads'] for n in calves) and any(n in rows['quads'] for n in glutes))
    check('Add exercise: the label reads Legs', pg.inner_text('#exSheetList .ex-sheet-label') == 'Legs')
    pg.fill('#exSheetQ', 'hip thrust'); pg.wait_for_timeout(200)
    check('Add exercise: plain search still works', 'Barbell Hip Thrust' in pg.evaluate("[...document.querySelectorAll('#exSheetList .ex-row span:first-child')].map(e=>e.textContent)"))
    check('no page errors', not errs, errs[:2])
    ctx.close()
    # The sheet fits at 390 and 320 on a leg lift with the long Legs list.
    for W in [390, 320]:
        ctx, pg, errs = page(b, W, 844)
        pg.evaluate("setSplit('upper-lower')"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate(CLOSE); go(pg, 'training')
        q = pg.evaluate("splitDayIds().flatMap(d=>splitDayExercises(d)).filter(Boolean).find(e=>e.muscle==='quads').id")
        pg.evaluate("(id)=>openSwapSheet(id)", q); pg.wait_for_timeout(150); pg.click('#swapSeeAll'); pg.wait_for_timeout(150)
        mb = pg.query_selector('#swapSheetAll .variant-more-btn')
        if mb: mb.click(); pg.wait_for_timeout(100)
        m = pg.evaluate("""()=>{const box=document.querySelector('#swapSheet .swap-sheet').getBoundingClientRect(),bad=[],small=[];
          document.querySelectorAll('#swapSheetAll .variant-chip, #swapSheetAll .variant-fav, #swapSheetAll .variant-hide').forEach(el=>{if(!el.offsetParent)return;const r=el.getBoundingClientRect();
          if(r.left<box.left-0.5||r.right>box.right+0.5)bad.push(el.textContent.trim().slice(0,20));
          if((el.classList.contains('variant-fav')||el.classList.contains('variant-hide'))&&(r.width<44||r.height<44))small.push(r.width)});
          return {bad,small,sw:document.documentElement.scrollWidth,vw:innerWidth}}""")
        check('%d: every row sits inside the sheet' % W, not m['bad'], m['bad'][:3])
        check('%d: star and hide are 44 px or more' % W, not m['small'], m['small'][:3])
        check('%d: no sideways scroll' % W, m['sw'] <= m['vw'], m)
        pg.screenshot(path=shot('879-swap-%d.png' % W))
        check('%d: no page errors' % W, not errs, errs[:2])
        ctx.close()
    b.close()
done()
