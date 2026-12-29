"""8.96 Change training plan from Settings (asked for). Settings shows the current plan and one Change training plan
button that opens the existing picker; the old Split buttons are gone and Edit maxes no longer has the button.
Upper Lower Athletic is picked from this path by real taps, and logged sets and maxes stay as they were."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from playwright.sync_api import sync_playwright

STORE = "JSON.stringify([localStorage.getItem('monk_sessions_v1'), localStorage.getItem('monk_mode_maxes_v1'), localStorage.getItem('monk_setcounts_v1')])"
VIS = "id => { const e = document.getElementById(id); return !!e && e.getClientRects().length > 0; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, 390, 844)
    pg.evaluate("document.querySelectorAll('#aboutIntro,.settings-modal-overlay').forEach(m=>m.style.display='none')")
    pg.evaluate("userMaxes.bench = 225; userMaxes.squat = 315; userMaxes.ohp = 95; persistMaxes()")
    before = pg.evaluate(STORE)
    start = pg.evaluate("activeSplitId")

    pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(300)
    s = pg.locator('#settingsModal')
    check('the old Split buttons are gone', pg.evaluate("document.querySelectorAll('[data-split]').length") == 0)
    check('Settings shows the current plan', pg.evaluate("document.getElementById('settingsPlanName').innerText") == pg.evaluate("splitSummary()")
          and pg.evaluate("activeSplit().label") in s.inner_text())
    btn = s.get_by_role('button', name='Change training plan', exact=True)
    check('Settings has one Change training plan button', btn.count() == 1 and btn.is_visible())
    btn.click(); pg.wait_for_timeout(300)
    check('it opens the existing picker and closes Settings', pg.evaluate(VIS, 'changePlanModal') and not pg.evaluate(VIS, 'settingsModal'))

    pg.locator('#cpDaysOptions .plan-days-opt', has_text='4 days').click(); pg.wait_for_timeout(300)
    opt = pg.locator('#cpStep2Options').get_by_role('button', name='Upper Lower Athletic')
    check('4 days offers Upper Lower Athletic', opt.count() == 1 and opt.is_visible())
    opt.click(); pg.wait_for_timeout(400)
    check('Upper Lower Athletic is now the plan', pg.evaluate("activeSplitId") == 'ula' and start != 'ula')
    check('the switch says so', 'Upper Lower Athletic' in pg.evaluate("document.getElementById('cpSuccessText').innerText"))
    check('logged sets, maxes and saved set counts unchanged', pg.evaluate(STORE) == before and pg.evaluate("[userMaxes.bench, userMaxes.squat, userMaxes.ohp]") == [225, 315, 95])
    pg.evaluate("closeChangePlanModal()")

    pg.evaluate("openSettingsModal()"); pg.wait_for_timeout(300)
    check('Settings now shows Upper Lower Athletic', 'Upper Lower Athletic' in pg.evaluate("document.getElementById('settingsPlanName').innerText"))
    pg.evaluate("closeSettingsModal()")

    pg.evaluate("openMaxesModal()"); pg.wait_for_timeout(300)
    check('Edit maxes has no Change training plan button', pg.evaluate("document.getElementById('changePlanBtn')") is None
          and 'change training plan' not in pg.locator('#maxesModal').inner_text().lower())
    check('Edit maxes keeps Reset maxes and Start new block', pg.evaluate(VIS, 'resetMaxesBtn') and pg.evaluate(VIS, 'startCycleBtn'))
    pg.evaluate("closeMaxesModal()")

    pg.reload(); pg.wait_for_timeout(1500)
    check('after a reload the plan and stored data hold', pg.evaluate("activeSplitId") == 'ula' and pg.evaluate(STORE) == before)
    check('no page errors', not errs, errs)
    b.close()
done()
