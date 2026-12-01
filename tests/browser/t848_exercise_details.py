"""8.48 item 5b: every catalog exercise has the required fields (id, name, primary muscle, movement pattern, equipment, default rep range, 2 to 3 short cues, one common mistake, optional video link). Fails the suite if any is missing. The Lift card shows the cues and the mistake of the movement on the card, and nothing borrowed from another lift."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
REQ = """EXERCISES.filter(e=>!e.custom).map(e=>{const miss=[];
  if(!e.id)miss.push('id'); if(!e.name)miss.push('name'); if(!e.muscle)miss.push('muscle'); if(!e.pattern)miss.push('pattern');
  if(!Array.isArray(e.equip)||!e.equip.length)miss.push('equipment');
  if(!Array.isArray(e.repRange)||e.repRange.length!==2||!(e.repRange[0]>0)||e.repRange[1]<e.repRange[0])miss.push('rep range');
  if(!Array.isArray(e.cues)||e.cues.length<2||e.cues.length>3||e.cues.some(c=>typeof c!=='string'||!c.trim()||c.length>90))miss.push('cues');
  if(typeof e.mistake!=='string'||!e.mistake.trim())miss.push('mistake');
  if(e.video!=null&&!/^https:\\/\\/\\S+$/.test(e.video))miss.push('video');
  return [e.id,miss]}).filter(x=>x[1].length)"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, w=390, h=844)
    miss = pg.evaluate(REQ)
    check('every exercise has every required field', not miss, miss[:8])
    n = pg.evaluate("EXERCISES.filter(e=>!e.custom).length")
    check('the catalog is not empty', n >= 100, n)
    txt = pg.evaluate("EXERCISES.map(e=>(e.cues||[]).join(' ')+' '+(e.mistake||'')).join(' ')")
    check('cues and mistakes have no dashes or exclamation marks', not re.search('[-–—!]', txt), re.findall('.{20}[-–—!].{5}', txt)[:3])
    # The card: cues and mistake for bench, borrowed nothing on a swap name outside the catalog.
    pg.evaluate(PA_OFF); go(pg, 'training'); pg.wait_for_timeout(400)
    rows = pg.evaluate("[...document.querySelectorAll('.lift-row')].filter(r=>r.offsetParent).map(r=>r.id.slice(4))")
    ex = rows[0]
    c = pg.evaluate("(id)=>[document.getElementById('cue-'+id).textContent, document.getElementById('mistake-'+id).textContent, document.getElementById('mistake-'+id).hidden]", ex)
    want = pg.evaluate("(id)=>[EX_BY_ID[id].cues.join(' '), EX_BY_ID[id].mistake]", ex)
    check('the Lift card shows the cues and the common mistake', c[0] == want[0] and want[1] in c[1] and not c[2], [c, want])
    nonlib = pg.evaluate("(id)=>{const ex=EX_BY_ID[id];return (EX_ALTS[id]||[]).filter(n=>!EX_BY_NAME[normName(n)]&&exVariants(ex).indexOf(n)!==-1)[0]||null}", ex)
    if nonlib:
        pg.evaluate("(a)=>{_swapEx=a[0];_swapPick=a[1];applySwap('today')}", [ex, nonlib]); pg.wait_for_timeout(300)
        c2 = pg.evaluate("(id)=>[document.getElementById('cue-'+id).hidden, document.getElementById('mistake-'+id).hidden, document.getElementById('cue-'+id).textContent]", ex)
        check('a swap name outside the catalog shows no borrowed cue or mistake (%s)' % nonlib, c2[0] and c2[1] and c2[2] == '', c2)
    lib = pg.evaluate("(id)=>{const ex=EX_BY_ID[id];return exVariants(ex).filter(n=>n!==ex.name&&EX_BY_NAME[normName(n)])[0]||null}", ex)
    if lib:
        pg.evaluate("(a)=>{_swapEx=a[0];_swapPick=a[1];applySwap('today')}", [ex, lib]); pg.wait_for_timeout(300)
        c3 = pg.evaluate("(a)=>[document.getElementById('cue-'+a[0]).textContent, EX_BY_NAME[normName(a[1])].cues.join(' '), document.getElementById('mistake-'+a[0]).textContent.indexOf(EX_BY_NAME[normName(a[1])].mistake)!==-1]", [ex, lib])
        check('a catalog swap (%s) shows its own cues and mistake' % lib, c3[0] == c3[1] and c3[2], c3)
    check('no page errors', not errs, errs)
    ctx.close(); b.close()
sys.exit(1 if done() else 0)
