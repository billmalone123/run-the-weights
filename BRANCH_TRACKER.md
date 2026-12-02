# Branch tracker

Updated 2026-12-02: fix-backfill-offplan shipped to master as 8.53 (see ~/Desktop/RTW-queue/OVERNIGHT_LOG.md). Live site: runtheweights.vercel.app (master). Previews sit behind Vercel login. Rollback tags: pre-final-2 (c2cacca, 8.49, v149), pre-final (9d6fa4b, 8.48, v146), pre-group1 (c903bde, 8.43, v130), pre-8.43 (a99bb41), pre-install-notice (5f92cfc), pre-launch-8.39 (6611d66).

| Branch | Commit | Build label | Cache | Status | Preview URL |
|---|---|---|---|---|---|
| master | c16db60 | 8.53 | v153 | Live, matches origin. Holds every branch below marked Merged. Live serves monk-mode-v153 and Version 8.53 | https://runtheweights.vercel.app |
| fix-backfill-offplan | c16db60 | 8.53 | v153 | Merged into master on 2026-12-02 (fast forward from b210310). Day strip and Logging for banner on Run, Quick Log, Body and Lift; off plan days show their real workout with View and Reopen; Notes and details under its lift. t854 220/0 on all four splits. Rollback: git push --force origin 'b210310:master' | https://runtheweights-5ng0lehcx-billmalone123s-projects.vercel.app |
| fix-reopen-order-runs | b210310 | 8.52 | v152 | Merged into master on 2026-12-02 (fast forward from 755b2c1). Reopen on a past day saves sets under that day's date; lifts stay in plan order; Run sheet Day picker (14 days), edit and delete past runs. t853 128/0 on all four splits | https://runtheweights-b7civrcdj-billmalone123s-projects.vercel.app |
| fix-details-visible | 572c806 | | v144 | Merged into master on 2026-12-01 (8.51, 755b2c1, v151). Notes and details showed nothing on exercise 2 and later on the Lift card (the row body stayed collapsed). t851 20/0 on all four splits | https://runtheweights-m1h1bxcyd-billmalone123s-projects.vercel.app |
| reopen-workout | 68d4f4f | 8.50 | v148 | Merged into master on 2026-12-01 (8.51, 755b2c1, v151). From local master 9ced357. Undo for 10 s after DONE and Finish, Reopen workout on the summary and Today, disabled after START BLOCK 2. t852 85/0 on all four splits | https://runtheweights-gqv30wyoz-billmalone123s-projects.vercel.app |
| install-notice | c903bde | 8.43 | v130 | Merged into master. Safe auto reload, two Get the app lines | https://runtheweights-hpun8ox7t-billmalone123s-projects.vercel.app |
| weight-consistency | 496aedb | 8.44 | v138 | Merged into master on 2026-12-01 (8.51, 755b2c1, v151) through combined-preview. Items 2 and 2b. Dec 1 rule: normal weeks keep the last logged weight with a Plan line; easy weeks and the week after use the plan. Also fixes the Down week restore line splitting the tips if and else | https://runtheweights-gfk9u2r7z-billmalone123s-projects.vercel.app |
| swap-load-ratio | 4e3737b | 8.45 | v140 | Merged into master on 2026-12-01 (8.51, 755b2c1, v151) through combined-preview. Item 3, item 2 fixes cherry picked (83d4990, 145db2e), t844 swap check updated | https://runtheweights-7cwpsckvp-billmalone123s-projects.vercel.app |
| swap-list-always-complete | 9d6ebbb | 8.46 | v141 | Merged into master on 2026-12-01 (8.51, 755b2c1, v151) through combined-preview. Item 3b, item 2 fixes cherry picked (7f30c65, 4254bfb); swap usage restore line moved out of the tips if and else | https://runtheweights-jrijax0c2-billmalone123s-projects.vercel.app |
| small-fixes | 7941776 | 8.47 | v134 | Merged into master on 2026-12-01 (9fa5f37, v145, live) | https://runtheweights-i07zx6f1f-billmalone123s-projects.vercel.app |
| exercise-details | 367eafa | 8.48 | v135 | Merged into master on 2026-12-01 (9d6fa4b, v146, live) | https://runtheweights-8a2lhx57f-billmalone123s-projects.vercel.app |
| view-finished-workout | bf9a3a9 | 8.49 | v136 | Merged into master on 2026-12-01 (8.51, 755b2c1, v151) through combined-preview. Pushed as 9ced357 then c2cacca | https://runtheweights-qvwdh10ds-billmalone123s-projects.vercel.app |
| cloud-backup-design | 45e2acd | | | Document only: CLOUD_BACKUP_DESIGN.md | https://runtheweights-gqhytz201-billmalone123s-projects.vercel.app |
| warmup-sets | 7d244a7 | 8.50 | v142 | Merged into master on 2026-12-01 (8.51, 755b2c1, v151) through combined-preview. Item 7, stacked on item 3, item 2 fixes cherry picked (1206321, c1d9503), t850 card weight check updated | https://runtheweights-dqe3fgl19-billmalone123s-projects.vercel.app |
| block-progress-history | e2fd3eb | none | v139 | Merged into master on 2026-12-01 (8.51, 755b2c1, v151) through combined-preview. Finding B: block 1 lifts stay on Progress after START BLOCK 2 (reads the archive, read only), from master | https://runtheweights-nfehep8zf-billmalone123s-projects.vercel.app |
| combined-preview | 6cdaef1 | 8.50 | v143 | Merged into master on 2026-12-01 (8.51) at the owner's request, as the fast path for its six branches. Items 5, 5b, 5c, finding B, 2, 3, 3b, 7 | https://runtheweights-7cw3ezpfm-billmalone123s-projects.vercel.app |
| block-rollover | 6611d66 | 8.40.1 | v125 | Merged into master (fast forward). Has master 8.39, the 8.39.1 hotfix, and the block trigger on the date rule | https://runtheweights-85xj8am5b-billmalone123s-projects.vercel.app |
| finish-card | 5f92cfc | 8.41 | v128 | Merged into master (fast forward). DONE on the workout screen, one message finish card with Share. Fallback names the workout Today leads with | https://runtheweights-ccvw3alh3-billmalone123s-projects.vercel.app (09a760d, before the fallback fix) |
| install-notice | bab4011 | 8.42 | v129 | Merged into master (fast forward), rebased on 8.41. First screen card, Coming from Safari, Moving to the Home Screen, Get the app page, versioned icons | https://runtheweights-nb0e9sdw7-billmalone123s-projects.vercel.app (5d3064e, before the rebase) |
| block-carryover-test | a99bb41 | 8.42 | v129 | Merged into master (fast forward) on 2026-11-30. Test branch on master 8.42: tests/fixtures/block-complete-backup.json (restorable finished block) and t842 (34 checks). Findings: the proposal rule differs from the prompt, Progress drops block 1 after START | https://runtheweights-3eff7om1e-billmalone123s-projects.vercel.app |
| hotfix-today-state | 862fb0b | 8.39.1 | v124 | Merged into master through block-rollover. Today state by date, Current week, Do this workout today, Reset this week | https://runtheweights-4yx7dv6t4-billmalone123s-projects.vercel.app |
| run-base | 03404ba | 8.39 | v122 | Merged into master | https://runtheweights-asltsgv7s-billmalone123s-projects.vercel.app |
| setup-max-reps | 53dd18d | 8.37d | v120 | Merged into master | https://runtheweights-63rqawkv0-billmalone123s-projects.vercel.app |
| intro-story | ea65706 | 8.37c | v119 | Merged into master | https://runtheweights-dqrmj1x85-billmalone123s-projects.vercel.app |
| week-lookahead | 17c1431 | 8.37 | v118 | Merged into master | https://runtheweights-pxuhi540e-billmalone123s-projects.vercel.app |
| 8.35a-analytics | 29e39a9 | 8.34 era | | Pushed so it is not only local | https://runtheweights-hjoqbnwlf-billmalone123s-projects.vercel.app |
| phase3-today-options | bc8266b | Phase 3 preview | | Pushed so it is not only local | None. Vercel made no deployment for this commit |
| fix-daylog | 8bfde59 | 8.35b | | Already on origin | |
| branch-tracker | this commit | | | This file, pushed so it is on GitHub. Not a build | |

## Notes

- 2026-12-02: master 755b2c1 (8.51, v151) to b210310 (8.52, v152), fast forward. Roll back: git push --force origin '755b2c1:master'.

- Final, 2026-12-01: master c2cacca (8.49, v149) to 755b2c1 (8.51, v151): combined-preview, reopen-workout and fix-details-visible merged, conflicts were the cache and version lines only. Roll back: git push --force origin 'pre-final-2^{commit}:master' (pre-final, 9d6fa4b, also undoes view-finished-workout).

- Group 1, 2026-12-01: tag pre-group1 = c903bde. master 9fa5f37 (small-fixes, v145) then 9d6fa4b (exercise-details, v146), both live. Roll back: git push --force origin 'pre-group1^{commit}:master'

- master went from 8.42 (a99bb41) to 8.43 (c903bde) on 2026-11-30, by fast forward from install-notice (queue item 1, approved). Roll back: git push --force origin 'pre-8.43^{commit}:master'

- 8.40 block-rollover preview before the hotfix merge (4f90d53) was runtheweights-rlxb7s7yr.
- master went from 8.41 (5f92cfc) to 8.42 (bab4011) on 2026-11-24, by fast forward from install-notice, at the owner's request. Tag pre-install-notice marks 5f92cfc. Roll back: git push --force origin 'pre-install-notice^{commit}:master'
- master went from 8.40.1 (6611d66) to 8.41 (5f92cfc) on 2026-11-24, by fast forward from finish-card, at the owner's request. Tag pre-launch-8.39 marks 6611d66. Roll back: git push --force origin pre-launch-8.39^{commit}:master
- master went from 8.39 (03404ba) to 8.40.1 (6611d66) on 2026-11-24, by fast forward from block-rollover, at the owner's request.

- block-rollover now includes master 8.39. Its block done card follows the calendar week rule. The earlier 8.38 preview (c8b8ac3) was runtheweights-1brlg2tw8.
- Earlier previews: intro-story at 898b7e1 was runtheweights-ovstjcpdp, and 8.37b at 91ec51e was runtheweights-k28xxku8a.
