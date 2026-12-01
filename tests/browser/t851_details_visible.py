"""Lift screen details are visible on every exercise, not only the first. For each split (3, 4, 5 and 6 days),
open every exercise slot of a lift day on the Lift card, tap Notes and details, and check on screen (not just in
the page): the row body, the target line, the form cue, the Common mistake line when the build has one, and the
note field. Also after a swap, after finishing exercise 1, and that other rows stay collapsed with no advanced
tools unless Advanced is on. Element screenshots of exercises 1 and 3 at 390 wide (RTW_SHOT_TAG names them before or after)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
TAG = os.environ.get('RTW_SHOT_TAG', 'after')
SPLITS = [('full-body', 3), ('upper-lower', 4), ('pplul', 5), ('arnold', 6)]
#  On screen: rendered, not display none or hidden, a real box, and inside the page width (not clipped).
MEAS = """(id) => {
  const row = document.getElementById('row-' + id);
  const vis = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return el.checkVisibility({ checkOpacity: true, visibilityProperty: true }) && r.height > 0 && r.width > 0 && r.left >= -1 && r.right <= innerWidth + 1; };
  const q = s => row && row.querySelector(s), cue = q('.lift-cue');
  return { body: vis(document.getElementById('body-' + id)), target: vis(q('.simple-target')),
    cue: cue && cue.textContent.trim() ? vis(cue) : 'none', mistake: q('.lift-mistake') ? vis(q('.lift-mistake')) : 'none',
    note: vis(q('#pnl-more-' + id + ' textarea, #pnl-more-' + id + ' input')),
    adv: [...(row ? row.querySelectorAll('.adv-card') : [])].some(e => e.checkVisibility()) && !document.body.classList.contains('advanced'),
    toggle: (document.querySelector('#planActive [onclick*=details]') || {}).textContent || '' };
}"""
OK = lambda m: m['body'] and m['target'] and m['cue'] in (True, 'none') and m['mistake'] in (True, 'none') and m['note']
def load(b, split):
    ctx, pg, errs = page(b, w=390, h=844)
    pg.evaluate("setSplit('%s')" % split); pg.reload(); pg.wait_for_timeout(1300)
    pg.evaluate("setRunning(true);document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')")
    go(pg, 'training'); pg.wait_for_timeout(400)
    day = pg.evaluate("activeSplit().week.filter(d => d !== 'rest' && !(SPLIT_DAYS[d]||{}).rest && paList(d).length >= 4)[0]")
    pg.evaluate("(d)=>switchDay(d)", day); pg.wait_for_timeout(400)
    return ctx, pg, errs, day
def details(pg, id):
    pg.evaluate("(id)=>paPickEx(id)", id); pg.wait_for_timeout(80)
    lab = pg.evaluate("(document.querySelector('#planActive [onclick*=details]')||{}).textContent||''")
    if lab == 'Notes and details': pg.click('#planActive [onclick*=details]'); pg.wait_for_timeout(120)
    return lab
with sync_playwright() as p:
    b = p.chromium.launch()
    for split, n in SPLITS:
        ctx, pg, errs, day = load(b, split)
        ids = pg.evaluate("paList(PA.day).map(x=>x.id)")
        check('%d day split (%s): a lift day with 4 or more exercises' % (n, split), len(ids) >= 4, [day, len(ids)])
        bad = []
        for i, id in enumerate(ids):
            lab = details(pg, id); m = pg.evaluate(MEAS, id)
            if lab != 'Notes and details' or not OK(m) or m['adv'] or m['toggle'] != 'Hide details': bad.append([i + 1, id, lab, m])
            others = pg.evaluate("(id)=>[...document.querySelectorAll('#plan .lift-row[id^=row-]')].filter(r=>r.id!=='row-'+id && r.querySelector('.lift-body').checkVisibility()).map(r=>r.id)", id)
            if others: bad.append([i + 1, id, 'other rows show their body', others])
        check('%d day split: every exercise (%d) shows its details one tap from the labeled Notes and details button' % (n, len(ids)), not bad, bad[:3])
        if split == 'upper-lower':
            for i in (0, 2):
                details(pg, ids[i])
                pg.evaluate("(id)=>document.getElementById('row-'+id).scrollIntoView({block:'start'})", ids[i]); pg.wait_for_timeout(150)
                #  Fixed and sticky bars hidden for the shot only, so they do not cover the stitched row.
                pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>/fixed|sticky/.test(getComputedStyle(e).position)&&!e.closest('.lift-row')).forEach(e=>{e.dataset.shotHide=e.style.visibility;e.style.visibility='hidden'})")
                pg.locator('#row-' + ids[i]).screenshot(path=shot('851-ex%d-%s-390.png' % (i + 1, TAG)))
                pg.evaluate("document.querySelectorAll('[data-shot-hide]').forEach(e=>{e.style.visibility=e.dataset.shotHide;delete e.dataset.shotHide})")
        pg.evaluate("(id)=>paPickEx(id)", ids[1]); pg.wait_for_timeout(80)
        check('%d day split: Hide details closes them again' % n, pg.evaluate("(id)=>{if(!PA.details)paToggle('details');paToggle('details');return !document.getElementById('body-'+id).checkVisibility()}", ids[1]))
        check('%d day split: no page errors' % n, not errs, errs)
        ctx.close()
    # A swapped exercise and a finished first exercise (4 day split).
    ctx, pg, errs, day = load(b, 'upper-lower'); ids = pg.evaluate("paList(PA.day).map(x=>x.id)")
    pg.evaluate("""(id)=>{const ex=EX_BY_ID[id],o=swapOptions(ex),n=(o.curated.concat(o.more)).filter(x=>x!==ex.name)[0];_swapEx=id;_swapPick=n;applySwap('today');}""", ids[2]); pg.wait_for_timeout(300)
    details(pg, ids[2]); m = pg.evaluate(MEAS, ids[2])
    check('a swapped exercise 3 shows its details', OK(m), m)
    pg.evaluate("(id)=>paPickEx(id)", ids[0])
    pg.evaluate("(()=>{let k=0;while(PA.ex===paList(PA.day)[0].id&&k<8){paLog();k++}})()"); pg.wait_for_timeout(300)
    cur = pg.evaluate("PA.ex"); details(pg, cur); m = pg.evaluate(MEAS, cur)
    check('after exercise 1 is finished, the next exercise shows its details', cur == ids[1] and OK(m), [cur, m])
    details(pg, ids[0]); m = pg.evaluate(MEAS, ids[0])
    check('the finished exercise 1, reopened, shows its details', OK(m), m)
    check('no page errors', not errs, errs)
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
