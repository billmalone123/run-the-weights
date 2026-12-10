"""8.89 add your own lift. Every lift picker (swap sheet, Add exercise, the free log search, the own plan editor) has a
top row that is always there: Create your own lift, or Add "<typed>" as your own lift, which saves in one tap with a
guessed group and adds it. Only the name is needed; group and equipment are optional in the details form. A typed
name that is an existing lift shows it first under Did you mean, and only a near match also offers to add. A saved lift
stays in the library through reload, a new block, a plan rebuild, a swap away and back, hide and unhide, and restores;
it leaves only by Delete, which asks first. The swap sheet's add now saves to the library too (before 8.89 it only
renamed the slot). Export, restore and the cloud backup builder carry it; an old backup restores. An existing profile
that only opens the pickers stays byte for byte identical."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
DUMP = "JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]))"
NAV = ('monk_mode_last_tab_v1', 'monk_mode_last_day_v1')
def stored(pg): return [kv for kv in json.loads(pg.evaluate(DUMP)) if kv[0] not in NAV]
def bad(t): return re.search(r'[‐-―!]| - |NaN|undefined', t)
def lib(pg, n): return pg.evaluate("n=>{var r=cxLib.find(x=>x.name===n);return r?{group:r.group,eq:r.eq||null,del:!!r.del}:null}", n)
def everywhere(pg, n):
    return pg.evaluate("""n=>{var r=cxLib.find(x=>x.name===n);if(!r||r.del)return 'not in library';
      if(liftSearch(n).indexOf(n)===-1)return 'not in search';if(!exerciseSearch(n,40).some(e=>e.name===n))return 'not in Add exercise';
      var g=swapGroupNames(r.group==='other'?'core':r.group);if(r.group!=='other'&&g.top.indexOf(n)===-1)return 'not with the usual lifts in its swap list';return 'ok'}""", n)
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- an existing profile that only opens the pickers ----------
    ctx, pg, errs = page(b, 390, 844)
    d0 = stored(pg)
    lat = pg.evaluate("splitDayIds().flatMap(d=>splitDayExercises(d)).filter(Boolean).find(e=>e.muscle==='lats').id")
    pg.evaluate("id=>openSwapSheet(id)", lat); pg.wait_for_timeout(200)
    check('swap sheet: Create your own lift is the top row before typing', pg.inner_text('#swapFindRes') == 'Create your own lift' and pg.is_visible('#swapFindAdd'))
    pg.evaluate("closeSwapSheet();openExSheet('session')"); pg.wait_for_timeout(200)
    check('Add exercise: Create your own lift is the first row before typing', pg.inner_text('#exSheetList .ex-row') == 'Create your own lift')
    pg.evaluate("closeExSheet()"); pg.reload(); pg.wait_for_timeout(1500)
    check('existing profile: opening the pickers changes nothing stored', stored(pg) == d0)
    check('existing profile: no page errors', not errs, errs[:2]); ctx.close()

    ctx, pg, errs = page(b, 390, 844)
    # ---------- typed text, one tap, from Add exercise ----------
    pg.evaluate("openExSheet('session')"); pg.fill('#exSheetQ', 'Zercher Good Morning'); pg.wait_for_timeout(200)
    top = pg.inner_text('#exSheetList .own-top')
    check('typed text: the top row reads Add "<typed>" as your own lift', top == 'Add "Zercher Good Morning" as your own lift', top)
    n0 = pg.evaluate("_qs.items.length")
    pg.click('#exSheetList .own-top'); pg.wait_for_timeout(300)
    check('one tap saves it with a guessed group', lib(pg, 'Zercher Good Morning') == {'group': 'legs', 'eq': None, 'del': False}, lib(pg, 'Zercher Good Morning'))
    check('and adds it to the current workout', pg.evaluate("_qs.items.length") == n0 + 1 and pg.evaluate("EX_BY_ID[_qs.items.slice(-1)[0].exId].name") == 'Zercher Good Morning')
    # ---------- Create your own lift, the details form ----------
    pg.evaluate("openExSheet('session')"); pg.wait_for_timeout(150)
    pg.click('#exSheetList .own-top'); pg.wait_for_timeout(200)
    check('Create your own lift opens the form, name empty', pg.is_visible('#ownName') and pg.input_value('#ownName') == '')
    pg.click('#ownSave'); pg.wait_for_timeout(150)
    check('the name is the only required field', pg.inner_text('#ownHint') == 'Give it a name first.')
    pg.fill('#ownName', 'Cable Pullover Probe'); pg.wait_for_timeout(150)
    check('group and equipment are guessed from the name', pg.evaluate("[document.querySelector('#ownGroups .on').dataset.v,document.querySelector('#ownEquip .on').dataset.v]") == ['back', 'cable'])
    pg.fill('#ownName', 'Band Pull Apart Probe'); pg.wait_for_timeout(150)
    pg.click('#ownGroups button[data-v="shoulders"]'); pg.wait_for_timeout(100)
    check('a picked group sticks', pg.input_value('#ownName') == 'Band Pull Apart Probe' and pg.evaluate("document.querySelector('#ownGroups .on').dataset.v") == 'shoulders')
    check('the form has no dash or exclamation mark', not bad(pg.inner_text('#exSheetList')))
    pg.click('#ownSave'); pg.wait_for_timeout(300)
    check('Save and add stores the picked group and the equipment', lib(pg, 'Band Pull Apart Probe') == {'group': 'shoulders', 'eq': 'band', 'del': False}, lib(pg, 'Band Pull Apart Probe'))
    check('the saved equipment is what the lift reads', pg.evaluate("nameEquip('Band Pull Apart Probe')") == 'band')
    # ---------- duplicates ----------
    pg.evaluate("openExSheet('session')"); pg.fill('#exSheetQ', 'bb squat'); pg.wait_for_timeout(200)
    t = pg.inner_text('#exSheetList')
    first = pg.evaluate("document.querySelector('#exSheetList .ex-row[data-id] span').textContent")
    check('a near match asks Did you mean, with that lift first', 'Did you mean Barbell Squat?' in t and first == 'Barbell Squat', [t[:100], first])
    check('and offers to add the typed name only as a choice', pg.inner_text('#exSheetList .own-top') == 'No, add "bb squat" as my own lift')
    pg.fill('#exSheetQ', 'ZERCHER  good morning'); pg.wait_for_timeout(200)
    check('an exact match of your own lift: Did you mean, no add row', 'Did you mean Zercher Good Morning?' in pg.inner_text('#exSheetList') and pg.locator('#exSheetList .own-top').count() == 0)
    n1 = pg.evaluate("cxLib.length")
    pg.evaluate("ownAdd('sheet','Barbell Squat')"); pg.wait_for_timeout(200)
    check('adding an exact library name makes no duplicate', pg.evaluate("cxLib.length") == n1 and not pg.evaluate("cxFind('Barbell Squat')"))
    pg.evaluate("closeExSheet()")
    # ---------- the swap sheet now saves to the library ----------
    pg.evaluate("id=>openSwapSheet(id)", lat); pg.fill('#swapFind', 'Kroc Row Probe'); pg.wait_for_timeout(200)
    check('swap sheet: typed text offers Add as your own lift', pg.inner_text('#swapFindAdd') == 'Add "Kroc Row Probe" as your own lift')
    pg.click('#swapFindAdd'); pg.wait_for_timeout(400)
    check('swap sheet: it becomes the lift and is saved in the library, Back group', pg.evaluate("id=>activeVariant(EX_BY_ID[id])", lat) == 'Kroc Row Probe' and lib(pg, 'Kroc Row Probe') == {'group': 'back', 'eq': None, 'del': False}, lib(pg, 'Kroc Row Probe'))
    names = ['Zercher Good Morning', 'Band Pull Apart Probe', 'Kroc Row Probe']
    def all_ok(tag):
        r = {n: everywhere(pg, n) for n in names}
        check(tag + ': every own lift is in the library, search and its swap list', all(v == 'ok' for v in r.values()), r)
    all_ok('after saving')
    usual = pg.evaluate("swapGroupNames('back').top.indexOf('Kroc Row Probe')")
    check('own lifts rank with the usual lifts', 0 <= usual < 8, usual)
    pg.reload(); pg.wait_for_timeout(1500); all_ok('reload')
    pg.evaluate("id=>{openSwapSheet(id);pickSwap('Pull Ups');applySwap('keep');closeSwapSheet()}", lat); pg.wait_for_timeout(300)
    all_ok('swapped away')
    check('swapped away, the slot is Pull Ups', pg.evaluate("id=>activeVariant(EX_BY_ID[id])", lat) == 'Pull Ups')
    pg.evaluate("id=>{openSwapSheet(id);document.getElementById('swapFind').value='kroc row probe';swapFindRun()}", lat); pg.wait_for_timeout(200)
    check('and back: search finds it again', 'Kroc Row Probe' in pg.inner_text('#swapFindRes'))
    pg.evaluate("id=>{swapFindPick('Kroc Row Probe');applySwap('keep');closeSwapSheet()}", lat); pg.wait_for_timeout(300)
    check('swapped back', pg.evaluate("id=>activeVariant(EX_BY_ID[id])", lat) == 'Kroc Row Probe')
    pg.evaluate("names=>{names.forEach(n=>hiddenEx.push(n));persistHiddenEx()}", names)
    check('hidden: out of search, kept in the library', all(n not in pg.evaluate("q=>liftSearch(q)", n) for n in names) and all(lib(pg, n) and not lib(pg, n)['del'] for n in names))
    pg.evaluate("names=>names.forEach(n=>unhideExercise(n))", names); all_ok('unhidden')
    pg.evaluate("setSplit('ppl')"); pg.wait_for_timeout(300); all_ok('plan rebuilt to PPL')
    pg.evaluate("setSplit('upper-lower')"); pg.wait_for_timeout(300); all_ok('plan rebuilt back')
    pg.evaluate("_blk=blockFresh();startBlock()"); pg.wait_for_timeout(500); all_ok('new block')
    pg.reload(); pg.wait_for_timeout(1500); all_ok('reload after the new block')
    # ---------- the free log and own plan pickers ----------
    pg.evaluate("setTrainStyle('free',3);goTab('quicklog')"); pg.wait_for_timeout(400)
    check('free log: Create your own lift shows before typing', 'Create your own lift' in pg.inner_text('#freeResults'))
    pg.fill('#freeSearchIn', 'Sissy Squat Probe'); pg.wait_for_timeout(200)
    check('free log: typed text offers Add as your own lift', pg.inner_text('#freeResults .own-top') == 'Add "Sissy Squat Probe" as your own lift')
    pg.click('#freeResults .own-top'); pg.wait_for_timeout(300)
    check('free log: saved with a guessed group', lib(pg, 'Sissy Squat Probe') == {'group': 'legs', 'eq': None, 'del': False})
    pg.evaluate("setTrainStyle('own',3);openOwnPlanEditor();opOpenAdd(0)"); pg.wait_for_timeout(300)
    check('own plan: Create your own lift shows before typing', 'Create your own lift' in pg.inner_text('#opResults'))
    pg.fill('#opSearch', 'Copenhagen Plank Probe'); pg.wait_for_timeout(200); pg.click('#opResults .own-top'); pg.wait_for_timeout(300)
    cid = pg.evaluate("(cxLib.find(r=>r.name==='Copenhagen Plank Probe')||{}).id")
    check('own plan: saved as core and added to the day', lib(pg, 'Copenhagen Plank Probe') == {'group': 'core', 'eq': None, 'del': False} and pg.evaluate("id=>ownPlan.days[0].ex.some(x=>x.id===id)", cid))
    pg.evaluate("closeOwnPlanEditor&&closeOwnPlanEditor();setTrainStyle('plan')")
    names += ['Sissy Squat Probe', 'Copenhagen Plank Probe']
    # ---------- delete asks first ----------
    pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(300)
    did = pg.evaluate("cxLib.find(r=>r.name==='Band Pull Apart Probe').id")
    pg.click('#cxLibList .bw-act[data-id="%s"]' % did); pg.wait_for_timeout(150)
    check('Delete asks first', 'Delete Band Pull Apart Probe?' in pg.inner_text('#cxLibList') and not lib(pg, 'Band Pull Apart Probe')['del'])
    pg.click('#cxLibList .cx-ask .bw-act:text-is("Keep")'); pg.wait_for_timeout(150)
    check('Keep keeps it', not lib(pg, 'Band Pull Apart Probe')['del'] and 'Delete Band Pull Apart Probe?' not in pg.inner_text('#cxLibList'))
    pg.click('#cxLibList .bw-act[data-id="%s"]' % did); pg.click('#cxLibList .cx-ask .bw-act:text-is("Delete")'); pg.wait_for_timeout(200)
    check('the second Delete removes it from lists, kept in storage', lib(pg, 'Band Pull Apart Probe')['del'] and 'Band Pull Apart Probe' not in pg.evaluate("liftSearch('band pull apart probe')"))
    pg.evaluate("closeSettingsModal&&closeSettingsModal()")
    names.remove('Band Pull Apart Probe')
    # ---------- export, cloud backup builder, restore ----------
    data = json.loads(pg.evaluate("JSON.stringify(buildBackupData())"))
    kept = {r['name']: r for r in data['customLib']['list']}
    check('the backup (export and cloud) carries every own lift, with equipment', all(n in kept for n in names) and kept['Band Pull Apart Probe'].get('eq') == 'band' and kept['Band Pull Apart Probe'].get('del') == 1, sorted(kept))
    check('no page errors so far', not errs, errs[:2]); ctx.close()
    ctx, pg, errs = page(b, 390, 844, seed=False)
    pg.evaluate("d=>applyBackupData(d)", data); pg.wait_for_timeout(600)
    r = {n: pg.evaluate("n=>!!cxFind(n)&&liftSearch(n).indexOf(n)!==-1", n) for n in names}
    check('restored on a fresh phone: every own lift is back and searchable', all(r.values()), r)
    check('restored: the deleted one stays deleted, with its equipment', lib(pg, 'Band Pull Apart Probe') == {'group': 'shoulders', 'eq': 'band', 'del': True})
    old = json.load(open(os.path.join(HERE, '..', 'fixtures', 'block-complete-backup.json')))
    pg.evaluate("d=>applyBackupData(d)", old); pg.wait_for_timeout(600)
    r = {n: pg.evaluate("n=>!!cxFind(n)&&liftSearch(n).indexOf(n)!==-1", n) for n in names}
    check('an old backup restores and removes no own lift', pg.evaluate("Object.keys(sessions).length") > 0 and all(r.values()), r)
    pg.reload(); pg.wait_for_timeout(1500)
    r = {n: pg.evaluate("n=>!!cxFind(n)", n) for n in names}
    check('and after a reload', all(r.values()), r)
    check('restore: no page errors', not errs, errs[:2]); ctx.close()
    b.close()
sys.exit(1 if done() else 0)
