"""8.55: remembered exercises, as a user, at 390 on all four splits.
Type a new lift and pick its muscle group once; it is saved in monk_custom_exercises_v1 (name, group, created).
Close and reopen the app: it is found again without typing (the swap list for its group, the name suggestions).
The same name in another case or spacing is never a second entry and never asks the group again. A swap into
it starts from its last logged weight with no percent text. Delete in Settings with Undo, restore a deleted one.
A backup and restore keeps it and merges, and an older backup without the key restores cleanly."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright
SPLITS = [('full-body', 3), ('upper-lower', 4), ('pplul', 5), ('arnold', 6)]
CLOSE = "document.querySelectorAll('.settings-modal-overlay').forEach(m=>m.style.display='none')"
LIB = "(JSON.parse(localStorage.getItem('monk_custom_exercises_v1')||'{}').list||[])"
EXPORT = "(()=>{let out=null;const o=URL.createObjectURL;const a=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){};URL.createObjectURL=function(bl){out=bl;return 'blob:x'};exportData();URL.createObjectURL=o;HTMLAnchorElement.prototype.click=a;return out?out.text():null})()"
IMPORT = """(txt)=>{const dt=new DataTransfer();dt.items.add(new File([txt],'b.json'));const i=document.createElement('input');i.type='file';i.files=dt.files;importData(i);}"""
NAME = 'Zercher Squat'
def reopen(pg):
    pg.reload(); pg.wait_for_timeout(1500); pg.evaluate(CLOSE)
class Rows(str):
    """The sheet text; `NAME in rows` matches a whole row name, not part of a longer one (8.56 library names)."""
    def __new__(cls, text, names): o = str.__new__(cls, text); o.names = names; return o
    def __contains__(self, x): return x in self.names or (x not in [NAME] and str.__contains__(self, x))
def sheet_search(pg, q):
    pg.evaluate("openExSheet('form')"); pg.fill('#exSheetQ', q); pg.wait_for_timeout(200)
    return Rows(pg.inner_text('#exSheetList'), pg.evaluate("[...document.querySelectorAll('#exSheetList .ex-row span:first-child')].map(s=>s.textContent)"))
with sync_playwright() as p:
    b = p.chromium.launch()
    for split, n in SPLITS:
        L = '%d day split (%s)' % (n, split)
        ctx, pg, errs = page(b, w=390, h=844)
        pg.evaluate("setSplit('%s')" % split); reopen(pg)
        try:
            # ---- Type a new lift in Quick Log, pick Legs once.
            go(pg, 'quicklog'); pg.click('#qlOldBtn'); pg.click('#quicklogPicker button'); pg.wait_for_timeout(200)
            pg.fill('#exSheetQ', NAME); pg.wait_for_timeout(200)
            # 8.89 (add-own-lift, asked for): the add row is now always at the top and reads Add "<typed>" as your own lift; it saves in one tap, and Set its muscle group, equipment or how you log it opens the details form.
            pg.click('#exSheetList .own-more'); pg.wait_for_timeout(200)
            chips = pg.evaluate("[...document.querySelectorAll('#ownGroups button')].map(b=>[b.innerText,Math.round(b.getBoundingClientRect().height)])")
            check(L + ': the details form offers seven muscle groups, 44 px', [c[0] for c in chips] == ['Chest', 'Back', 'Shoulders', 'Arms', 'Legs', 'Core', 'Other'] and min(c[1] for c in chips) >= 44, chips)
            pg.click('#ownGroups button:text-is("Legs")'); pg.click('#ownSave'); pg.wait_for_timeout(300)
            lib = pg.evaluate(LIB)
            check(L + ': saved once with name, group and created date', len(lib) == 1 and lib[0]['name'] == NAME and lib[0]['group'] == 'legs' and lib[0]['created'] == pg.evaluate("todayKey()") and lib[0]['id'], lib)
            cid = lib[0]['id']
            check(L + ': the Quick Log form opens on it', pg.inner_text('#quicklogFormTitle') == NAME)
            pg.fill('#qlWeight', '135'); pg.fill('#qlReps', '5'); pg.click('#qlSaveBtn'); pg.wait_for_timeout(250)
            # ---- Close and reopen: found again without typing.
            reopen(pg)
            check(L + ': after reopening it is still saved', [x['name'] for x in pg.evaluate(LIB)] == [NAME])
            opts = pg.evaluate("[...document.querySelectorAll('#cxNames option')].map(o=>o.value)")
            check(L + ': it is in the name suggestions of every add field', opts == [NAME] and pg.evaluate("['freeNewName'].every(id=>{const e=document.getElementById(id);return !e||e.getAttribute('list')==='cxNames'})"), opts)
            legs = pg.evaluate("(()=>{for(const d of splitDayIds())for(const x of splitDayExercises(d))if(!x.custom&&MUSCLE_GROUP[x.muscle]==='legs')return [d,x.id];return null})()")
            go(pg, 'training'); pg.evaluate("(a)=>{switchDay(a[0]);openSwapSheet(a[1])}", legs); pg.wait_for_timeout(300)
            usual = pg.evaluate("(id)=>swapOptions(EX_BY_ID[id]).curated", legs[1])
            check(L + ': the swap list for a legs lift has it with your usual lifts, ahead of the library extras', NAME in usual, usual)
            pg.click('#swapSeeAll'); pg.wait_for_timeout(200)
            check(L + ': See all shows it without typing', pg.is_visible('#swapSheetAll .variant-chip[data-name="%s"]' % NAME))
            arms = pg.evaluate("(()=>{for(const d of splitDayIds())for(const x of splitDayExercises(d))if(MUSCLE_GROUP[x.muscle]==='chest')return x.id;return null})()")
            check(L + ': and not in the list for a chest lift', NAME not in pg.evaluate("(id)=>{const o=swapOptions(EX_BY_ID[id]);return o.curated.concat(o.more)}", arms))
            # ---- Swap into it: its last weight, no percent text.
            pg.click('#swapSheetAll .variant-chip[data-name="%s"]' % NAME); pg.wait_for_timeout(400)
            pg.evaluate("typeof closeSwapSheet==='function'&&closeSwapSheet()")
            pg.evaluate("(id)=>paPickEx(id)", legs[1]); pg.wait_for_timeout(250)
            card = pg.evaluate("document.querySelector('#planActive .pa-card').innerText")
            check(L + ': swapped in, the card starts from its last weight, 135', pg.evaluate("[activeVariant(EX_BY_ID[PA.ex]),PA.wLb]") == [NAME, 135], [pg.evaluate("[activeVariant(EX_BY_ID[PA.ex]),PA.wLb]"), card[:120]])
            check(L + ': and says nothing about percentages', '%' not in card and 'percent' not in card.lower(), card[:200])
            # ---- The same name again, other case and spacing: no second entry, no question.
            t = sheet_search(pg, 'zercher  SQUAT')
            # 8.89: an existing name is offered as Did you mean, not added again.
            check(L + ': the add sheet finds it, no Add as new', ('Did you mean %s?' % NAME) in t and NAME in t and 'as your own lift' not in t and 'as my own lift' not in t, t[:120])
            pg.evaluate("closeExSheet()")
            go(pg, 'training'); pg.evaluate("window.paOn=function(){return false};renderPlanActive()"); d0 = pg.evaluate("splitDayIds()[0]")
            # 8.94 (asked for): Add exercise opens the swap search; the same name is found, not added again.
            pg.evaluate("(d)=>{switchDay(d);addExOpen(d)}", d0); pg.wait_for_timeout(200)
            pg.fill('#swapFind', 'ZERCHER squat'); pg.wait_for_timeout(150)
            st = pg.inner_text('#swapFindRes')
            check(L + ': typing it in Lift Add exercise finds the saved lift: Did you mean', ('Did you mean %s?' % NAME) in st and 'as your own lift' not in st, st[:120])
            pg.press('#swapFind', 'Enter'); pg.wait_for_timeout(300)
            lib = pg.evaluate(LIB)
            check(L + ': added to the day under the same exercise, still one saved entry', len(lib) == 1 and pg.evaluate("(a)=>(dayAdded[currentTrainWeek+'|'+a[0]]||[]).indexOf(a[1])!==-1", [d0, cid]), lib)
            pg.evaluate("delete window.paOn"); reopen(pg)
            # ---- Delete with Undo, then restore from Settings.
            pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(300)
            # 8.89 (add-own-lift, asked for): Delete asks first; the second Delete confirms.
            pg.click('#cxLibList .bw-act:text-is("Delete")'); pg.wait_for_timeout(150)
            check(L + ': Delete asks first', 'Delete %s?' % NAME in pg.inner_text('#cxLibList') and pg.evaluate(LIB)[0].get('del') is None)
            pg.click('#cxLibList .cx-ask .bw-act:text-is("Delete")'); pg.wait_for_timeout(200)
            gone = pg.evaluate(LIB)[0].get('del') == 1 and NAME not in sheet_search(pg, 'zercher')
            pg.evaluate("closeExSheet();openSettingsModal()")
            check(L + ': Delete hides it from search, kept in storage, Undo offered', gone and pg.is_visible('#swapToast .swap-undo'))
            pg.evaluate("cxUndoDelete()"); pg.wait_for_timeout(150)
            check(L + ': Undo brings it back', not pg.evaluate(LIB)[0].get('del') and NAME in sheet_search(pg, 'zercher'))
            pg.evaluate("closeExSheet();openSettingsModal()"); pg.click('#cxLibList .bw-act:text-is("Delete")'); pg.wait_for_timeout(150)
            pg.click('#cxLibList .cx-ask .bw-act:text-is("Delete")'); pg.wait_for_timeout(200); pg.evaluate("undoToastHide()")  # 8.89: the second Delete confirms
            check(L + ': a deleted one is listed under Deleted with Restore', 'Deleted' in pg.inner_text('#cxLibList') and pg.is_visible('#cxLibList .bw-act:text-is("Restore")'))
            pg.click('#cxLibList .bw-act:text-is("Restore")'); pg.wait_for_timeout(200)
            check(L + ': Restore brings it back', not pg.evaluate(LIB)[0].get('del') and 'Deleted' not in pg.inner_text('#cxLibList'))
            check(L + ': its logged set never went away', pg.evaluate("(id)=>(sessions[id]||[]).length", cid) >= 1)
            pg.evaluate(CLOSE)
            # ---- Backup, then restore keeps it and merges.
            bk = pg.evaluate(EXPORT)
            check(L + ': the backup holds it', [x['name'] for x in json.loads(bk).get('customLib', {}).get('list', [])] == [NAME])
            pg.evaluate("localStorage.removeItem('monk_custom_exercises_v1');localStorage.removeItem('monk_custom_ex_v1');idbSet('cxLib',null);idbSet('customEx',{})")
            reopen(pg)
            pg.evaluate("addAnyDayExercise('Sissy Squat','legs')")
            pg.evaluate(IMPORT, bk); pg.wait_for_timeout(2200); pg.evaluate(CLOSE)
            names = sorted(x['name'] for x in pg.evaluate(LIB))
            check(L + ': restore brings it back and keeps the one made since (merge)', names == ['Sissy Squat', NAME], names)
            check(L + ': after restore it still opens in search', NAME in sheet_search(pg, 'zercher')); pg.evaluate("closeExSheet()")
            # ---- An older backup without the key restores cleanly.
            old = json.loads(bk); old.pop('customLib', None); old['customEx'] = {}
            errs0 = len(errs)
            pg.evaluate(IMPORT, json.dumps(old)); pg.wait_for_timeout(2200); pg.evaluate(CLOSE)
            names = sorted(x['name'] for x in pg.evaluate(LIB))
            check(L + ': an older backup restores with no error and wipes nothing', len(errs) == errs0 and names == ['Sissy Squat', NAME], [names, errs[errs0:]])
        except Exception as ex:
            check(L + ': ran to the end', False, str(ex).replace('\n', ' ')[:400])
        check(L + ': no page errors', not errs, errs[:2])
        ctx.close()
    b.close()
sys.exit(1 if done() else 0)
