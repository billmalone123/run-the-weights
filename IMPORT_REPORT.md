# Exercise library import (8.56)

## License decision

- **maxwu/exercises-dataset** (`data/exercises.json`): MIT License. Used for names, equipment, body part and target muscle only. Its instruction text, translations, images and videos are not used. The images in that dataset credit a third party (Gym Visual), so no media is taken.
- **yuhonas/free-exercise-db** (`dist/exercises.json`): the Unlicense (public domain). Used to cross check names. No text taken.
- Raw files live outside the repo in `~/Desktop/RTW-queue/data/` and are not committed.
- Every cue is original and listed in `EXERCISE_CUES_REVIEW.md`. Credit line in Settings and in `CREDITS.md`.

## Counts

| Step | Count |
|---|---|
| Source rows (maxwu) | 1324 |
| Mapped to our muscles and equipment, after dropping stretches, kettlebell, ball and roller work, odd variants | 531 |
| Dropped as already in the app (same name, or same words ignoring barbell, machine, flat, standing) | 80 |
| Unique new names left | 434 |
| Curated and added | 257 |
| Of those, also found by name in free-exercise-db | 42 |
| Library before | 143 (ids unchanged) |
| Library after | 400 |

### By muscle group (whole library)

| Group | Lifts |
|---|---|
| Chest | 47 |
| Back | 52 |
| Shoulders | 55 |
| Arms | 81 |
| Legs | 103 |
| Core | 41 |
| Other | 21 |

### By app muscle (whole library, added in brackets)

| Muscle | Lifts |
|---|---|
| chest | 47 (+28) |
| lats | 27 (+17) |
| upper-back | 25 (+16) |
| delts | 33 (+26) |
| side-delts | 9 (+2) |
| rear-delts | 13 (+5) |
| biceps | 38 (+30) |
| triceps | 43 (+30) |
| quads | 46 (+32) |
| hamstrings | 21 (+12) |
| glutes | 25 (+10) |
| calves | 11 (+6) |
| core | 41 (+34) |
| full-body | 21 (+9) |

Side delts (9), rear delts (13) and calves (11) are under 20 on their own because after dedupe the source has few clean, distinct names for them. Counted as Shoulders and Legs they are well over 20.

### Added, by equipment

| Equipment | Added |
|---|---|
| dumbbell | 60 |
| cable | 50 |
| barbell | 47 |
| bodyweight | 47 |
| machine | 22 |
| band | 17 |
| smith | 13 |
| rope | 1 |

Equipment maps to the existing "Equipment you have" tags (equipOwned). There is no `monk_gym_type_v1` key in the app, so the gym filter is that equipment list. Kettlebell, stability ball, bosu and foam roller lifts were left out because the app has no tag for them.

## Dedupe

- Names compared after lower casing, removing spaces and punctuation and a trailing s.
- Also compared as word sets ignoring barbell, machine, flat, standing, biceps, triceps and body weight, so Barbell Bench Press matches Flat Barbell Bench Press and Machine Leg Extension matches Leg Extension Machine.
- Within the source, the best scored of each name kept (found in free-exercise-db, short, common equipment).
- Hand dropped: about 120 odd or rare names (for example Swing 360, Frankenstein Squat, Korean Dips, Clock Push Up).

## Curated list

| Id | Name | Muscle | Equipment | Reps |
|---|---|---|---|---|
| mx-cable-shrug | Cable Shrug | upper-back | cable | 10 to 15 |
| mx-power-clean | Power Clean | full-body | barbell | 8 to 15 |
| mx-barbell-lunge | Barbell Lunge | quads | barbell | 8 to 12 |
| mx-barbell-shrug | Barbell Shrug | upper-back | barbell | 10 to 15 |
| mx-cable-deadlift | Cable Deadlift | hamstrings | cable | 8 to 12 |
| mx-dumbbell-clean | Dumbbell Clean | full-body | dumbbell | 8 to 15 |
| mx-dumbbell-lunge | Dumbbell Lunge | quads | dumbbell | 8 to 12 |
| mx-dumbbell-shrug | Dumbbell Shrug | upper-back | dumbbell | 10 to 15 |
| mx-dumbbell-squat | Dumbbell Squat | quads | dumbbell | 8 to 12 |
| mx-cable-hip-adduction | Cable Hip Adduction | quads | cable | 10 to 15 |
| mx-cable-preacher-curl | Cable Preacher Curl | biceps | cable | 10 to 15 |
| mx-cable-seated-crunch | Cable Seated Crunch | core | cable | 10 to 20 |
| mx-dumbbell-rear-lunge | Dumbbell Rear Lunge | quads | dumbbell | 8 to 12 |
| mx-cable-reverse-crunch | Cable Reverse Crunch | core | cable | 10 to 20 |
| mx-cable-shoulder-press | Cable Shoulder Press | delts | cable | 8 to 12 |
| mx-machine-preacher-curl | Machine Preacher Curl | biceps | machine | 10 to 15 |
| mx-ring-dip | Ring Dip | triceps | bodyweight | 8 to 12 |
| mx-tuck-crunch | Tuck Crunch | core | bodyweight | 10 to 20 |
| mx-janda-sit-up | Janda Sit Up | core | bodyweight | 10 to 20 |
| mx-russian-twist | Russian Twist | core | bodyweight | 10 to 20 |
| mx-decline-crunch | Decline Crunch | core | bodyweight | 10 to 20 |
| mx-glute-ham-raise | Glute Ham Raise | hamstrings | bodyweight | 10 to 15 |
| mx-jackknife-sit-up | Jackknife Sit Up | core | bodyweight | 10 to 20 |
| mx-mountain-climber | Mountain Climber | full-body | bodyweight | 8 to 15 |
| mx-cross-body-crunch | Cross Body Crunch | core | bodyweight | 10 to 20 |
| mx-donkey-calf-raise | Donkey Calf Raise | calves | bodyweight | 10 to 15 |
| mx-handstand-push-up | Handstand Push Up | triceps | bodyweight | 8 to 12 |
| mx-weighted-pull-up | Weighted Pull Up | lats | bodyweight | 8 to 12 |
| mx-weighted-bench-dip | Weighted Bench Dip | triceps | bodyweight | 8 to 12 |
| mx-barbell-rear-delt-row | Barbell Rear Delt Row | rear-delts | barbell | 8 to 12 |
| mx-barbell-side-split-squat | Barbell Side Split Squat | quads | barbell | 8 to 12 |
| mx-dumbbell-prone-incline-curl | Dumbbell Prone Incline Curl | biceps | dumbbell | 10 to 15 |
| mx-cable-incline-triceps-extension | Cable Incline Triceps Extension | triceps | cable | 10 to 15 |
| mx-band-assisted-pull-up | Band Assisted Pull Up | lats | band | 8 to 12 |
| mx-smith-machine-hip-raise | Smith Machine Hip Raise | core | smith | 10 to 20 |
| mx-smith-machine-leg-press | Smith Machine Leg Press | quads | smith | 8 to 12 |
| mx-smith-machine-upright-row | Smith Machine Upright Row | delts | smith | 8 to 12 |
| mx-deep-push-up | Deep Push Up | chest | dumbbell | 8 to 12 |
| mx-cable-low-fly | Cable Low Fly | chest | cable | 10 to 15 |
| mx-cable-kickback | Cable Kickback | triceps | cable | 10 to 15 |
| mx-cable-pushdown | Cable Pushdown | triceps | cable | 10 to 15 |
| mx-cable-drag-curl | Cable Drag Curl | biceps | cable | 10 to 15 |
| mx-cable-lying-fly | Cable Lying Fly | chest | cable | 10 to 15 |
| mx-dumbbell-burpee | Dumbbell Burpee | full-body | dumbbell | 8 to 15 |
| mx-barbell-jm-press | Barbell JM Press | triceps | barbell | 8 to 12 |
| mx-barbell-pullover | Barbell Pullover | lats | barbell | 10 to 15 |
| mx-barbell-thruster | Barbell Thruster | full-body | barbell | 8 to 15 |
| mx-cable-middle-fly | Cable Middle Fly | chest | cable | 10 to 15 |
| mx-machine-high-row | Machine High Row | upper-back | machine | 8 to 12 |
| mx-barbell-drag-curl | Barbell Drag Curl | biceps | barbell | 10 to 15 |
| mx-barbell-pin-press | Barbell Pin Press | triceps | barbell | 8 to 12 |
| mx-cable-bench-press | Cable Bench Press | chest | cable | 8 to 12 |
| mx-cable-decline-fly | Cable Decline Fly | chest | cable | 10 to 15 |
| mx-cable-front-raise | Cable Front Raise | delts | cable | 10 to 15 |
| mx-cable-incline-fly | Cable Incline Fly | chest | cable | 10 to 15 |
| mx-cable-seated-curl | Cable Seated Curl | biceps | cable | 10 to 15 |
| mx-cable-side-crunch | Cable Side Crunch | core | cable | 10 to 20 |
| mx-cable-upright-row | Cable Upright Row | delts | cable | 8 to 12 |
| mx-dumbbell-deadlift | Dumbbell Deadlift | hamstrings | dumbbell | 8 to 12 |
| mx-dumbbell-rear-fly | Dumbbell Rear Fly | rear-delts | dumbbell | 10 to 15 |
| mx-barbell-deep-squat | Barbell Deep Squat | quads | barbell | 8 to 12 |
| mx-barbell-jump-squat | Barbell Jump Squat | quads | barbell | 8 to 12 |
| mx-barbell-rear-lunge | Barbell Rear Lunge | quads | barbell | 8 to 12 |
| mx-barbell-wide-squat | Barbell Wide Squat | quads | barbell | 8 to 12 |
| mx-cable-reverse-curl | Cable Reverse Curl | biceps | cable | 10 to 15 |
| mx-cable-seated-twist | Cable Seated Twist | core | cable | 10 to 20 |
| mx-cable-standing-fly | Cable Standing Fly | chest | cable | 10 to 15 |
| mx-machine-seated-dip | Machine Seated Dip | triceps | machine | 8 to 12 |
| mx-machine-seated-fly | Machine Seated Fly | chest | machine | 10 to 15 |
| mx-machine-seated-row | Machine Seated Row | upper-back | machine | 8 to 12 |
| mx-barbell-front-raise | Barbell Front Raise | delts | barbell | 10 to 15 |
| mx-barbell-upright-row | Barbell Upright Row | delts | barbell | 8 to 12 |
| mx-cable-decline-press | Cable Decline Press | chest | cable | 8 to 12 |
| mx-cable-overhead-curl | Cable Overhead Curl | biceps | cable | 10 to 15 |
| mx-dumbbell-push-press | Dumbbell Push Press | delts | dumbbell | 8 to 12 |
| mx-dumbbell-tate-press | Dumbbell Tate Press | triceps | dumbbell | 8 to 12 |
| mx-machine-biceps-curl | Machine Biceps Curl | biceps | machine | 10 to 15 |
| mx-barbell-seated-twist | Barbell Seated Twist | core | barbell | 10 to 20 |
| mx-dumbbell-cuban-press | Dumbbell Cuban Press | delts | dumbbell | 8 to 12 |
| mx-dumbbell-decline-fly | Dumbbell Decline Fly | chest | dumbbell | 10 to 15 |
| mx-dumbbell-front-raise | Dumbbell Front Raise | delts | dumbbell | 10 to 15 |
| mx-dumbbell-hammer-curl | Dumbbell Hammer Curl | biceps | dumbbell | 10 to 15 |
| mx-dumbbell-seated-curl | Dumbbell Seated Curl | biceps | dumbbell | 10 to 15 |
| mx-dumbbell-upright-row | Dumbbell Upright Row | delts | dumbbell | 8 to 12 |
| mx-barbell-preacher-curl | Barbell Preacher Curl | biceps | barbell | 10 to 15 |
| mx-barbell-zercher-squat | Barbell Zercher Squat | quads | barbell | 8 to 12 |
| mx-cable-kneeling-crunch | Cable Kneeling Crunch | core | cable | 10 to 20 |
| mx-dumbbell-goblet-squat | Dumbbell Goblet Squat | quads | dumbbell | 8 to 12 |
| mx-dumbbell-zottman-curl | Dumbbell Zottman Curl | biceps | dumbbell | 10 to 15 |
| mx-machine-seated-crunch | Machine Seated Crunch | core | machine | 10 to 20 |
| mx-barbell-overhead-squat | Barbell Overhead Squat | quads | barbell | 8 to 12 |
| mx-dumbbell-preacher-curl | Dumbbell Preacher Curl | biceps | dumbbell | 10 to 15 |
| mx-landmine-lateral-raise | Landmine Lateral Raise | side-delts | barbell | 10 to 15 |
| mx-machine-back-extension | Machine Back Extension | hamstrings | machine | 10 to 15 |
| mx-machine-military-press | Machine Military Press | delts | machine | 8 to 12 |
| mx-machine-unilateral-row | Machine Unilateral Row | upper-back | machine | 8 to 12 |
| mx-barbell-jefferson-squat | Barbell Jefferson Squat | quads | barbell | 8 to 12 |
| mx-barbell-lying-extension | Barbell Lying Extension | triceps | barbell | 10 to 15 |
| mx-barbell-decline-pullover | Barbell Decline Pullover | chest | barbell | 10 to 15 |
| mx-cable-concentration-curl | Cable Concentration Curl | biceps | cable | 10 to 15 |
| mx-cable-underhand-pulldown | Cable Underhand Pulldown | lats | cable | 8 to 12 |
| mx-dumbbell-seated-kickback | Dumbbell Seated Kickback | triceps | dumbbell | 10 to 15 |
| mx-dumbbell-supported-squat | Dumbbell Supported Squat | quads | dumbbell | 8 to 12 |
| mx-dumbbell-concentration-curl | Dumbbell Concentration Curl | biceps | dumbbell | 10 to 15 |
| mx-machine-reverse-hyperextension | Machine Reverse Hyperextension | glutes | machine | 10 to 15 |
| mx-burpee | Burpee | full-body | bodyweight | 8 to 15 |
| mx-chest-dip | Chest Dip | chest | bodyweight | 8 to 12 |
| mx-band-shrug | Band Shrug | upper-back | band | 10 to 15 |
| mx-band-squat | Band Squat | quads | band | 8 to 12 |
| mx-triceps-dip | Triceps Dip | triceps | bodyweight | 8 to 12 |
| mx-band-step-up | Band Step Up | quads | band | 8 to 12 |
| mx-band-y-raise | Band Y Raise | delts | band | 10 to 15 |
| mx-floor-crunch | Floor Crunch | core | bodyweight | 10 to 20 |
| mx-curtsey-squat | Curtsey Squat | quads | bodyweight | 8 to 12 |
| mx-biceps-pull-up | Biceps Pull Up | lats | bodyweight | 8 to 12 |
| mx-hyperextension | Hyperextension | hamstrings | bodyweight | 10 to 15 |
| mx-quarter-sit-up | Quarter Sit Up | core | bodyweight | 10 to 20 |
| mx-band-front-raise | Band Front Raise | delts | band | 10 to 15 |
| mx-seated-leg-raise | Seated Leg Raise | core | bodyweight | 10 to 20 |
| mx-band-seated-twist | Band Seated Twist | core | band | 10 to 20 |
| mx-floor-triceps-dip | Floor Triceps Dip | triceps | bodyweight | 8 to 12 |
| mx-hanging-hip-raise | Hanging Hip Raise | core | bodyweight | 10 to 20 |
| mx-side-hip-abduction | Side Hip Abduction | glutes | bodyweight | 10 to 15 |
| mx-band-bicycle-crunch | Band Bicycle Crunch | core | band | 10 to 20 |
| mx-bench-hip-extension | Bench Hip Extension | glutes | bodyweight | 10 to 15 |
| mx-smith-machine-shrug | Smith Machine Shrug | upper-back | smith | 10 to 15 |
| mx-band-standing-crunch | Band Standing Crunch | core | band | 10 to 20 |
| mx-floor-oblique-crunch | Floor Oblique Crunch | core | bodyweight | 10 to 20 |
| mx-smith-machine-deadlift | Smith Machine Deadlift | glutes | smith | 8 to 12 |
| mx-band-concentration-curl | Band Concentration Curl | biceps | band | 10 to 15 |
| mx-band-underhand-pulldown | Band Underhand Pulldown | lats | band | 8 to 12 |
| mx-smith-machine-bent-over-row | Smith Machine Bent Over Row | upper-back | smith | 8 to 12 |
| mx-dumbbell-one-arm-upright-row | Dumbbell One Arm Upright Row | delts | dumbbell | 8 to 12 |
| mx-dumbbell-one-arm-shoulder-press | Dumbbell One Arm Shoulder Press | delts | dumbbell | 8 to 12 |
| mx-smith-machine-incline-bench-press | Smith Machine Incline Bench Press | chest | smith | 8 to 12 |
| mx-dumbbell-one-arm-triceps-extension | Dumbbell One Arm Triceps Extension | triceps | dumbbell | 10 to 15 |
| mx-jump-rope | Jump Rope | full-body | rope | 8 to 15 |
| mx-one-arm-dip | One Arm Dip | triceps | bodyweight | 8 to 12 |
| mx-one-leg-squat | One Leg Squat | quads | bodyweight | 8 to 12 |
| mx-weighted-crunch | Weighted Crunch | core | bodyweight | 10 to 20 |
| mx-ez-bar-seated-curl | EZ Bar Seated Curl | biceps | barbell | 10 to 15 |
| mx-ez-bar-spider-curl | EZ Bar Spider Curl | biceps | barbell | 10 to 15 |
| mx-barbell-press-sit-up | Barbell Press Sit Up | core | barbell | 10 to 20 |
| mx-cable-low-seated-row | Cable Low Seated Row | upper-back | cable | 8 to 12 |
| mx-weighted-front-plank | Weighted Front Plank | core | bodyweight | 10 to 20 |
| mx-weighted-front-raise | Weighted Front Raise | delts | bodyweight | 10 to 15 |
| mx-weighted-triceps-dip | Weighted Triceps Dip | triceps | bodyweight | 8 to 12 |
| mx-barbell-bent-over-row | Barbell Bent Over Row | upper-back | barbell | 8 to 12 |
| mx-barbell-low-bar-squat | Barbell Low Bar Squat | quads | barbell | 8 to 12 |
| mx-cable-close-grip-curl | Cable Close Grip Curl | biceps | cable | 10 to 15 |
| mx-cable-rope-seated-row | Cable Rope Seated Row | upper-back | cable | 8 to 12 |
| mx-barbell-high-bar-squat | Barbell High Bar Squat | quads | barbell | 8 to 12 |
| mx-cambered-bar-lying-row | Cambered Bar Lying Row | upper-back | barbell | 8 to 12 |
| mx-weighted-russian-twist | Weighted Russian Twist | core | bodyweight | 10 to 20 |
| mx-barbell-clean-and-press | Barbell Clean and Press | full-body | barbell | 8 to 15 |
| mx-cable-incline-bench-row | Cable Incline Bench Row | upper-back | cable | 8 to 12 |
| mx-cable-lying-biceps-curl | Cable Lying Biceps Curl | biceps | cable | 10 to 15 |
| mx-barbell-wide-bench-press | Barbell Wide Bench Press | chest | barbell | 8 to 12 |
| mx-cable-seated-chest-press | Cable Seated Chest Press | chest | cable | 8 to 12 |
| mx-cable-supine-reverse-fly | Cable Supine Reverse Fly | rear-delts | cable | 10 to 15 |
| mx-cable-wide-grip-pulldown | Cable Wide Grip Pulldown | lats | cable | 8 to 12 |
| mx-dumbbell-incline-t-raise | Dumbbell Incline T Raise | delts | dumbbell | 10 to 15 |
| mx-dumbbell-incline-y-raise | Dumbbell Incline Y Raise | upper-back | dumbbell | 10 to 15 |
| mx-dumbbell-lying-wide-curl | Dumbbell Lying Wide Curl | biceps | dumbbell | 10 to 15 |
| mx-dumbbell-rear-delt-raise | Dumbbell Rear Delt Raise | rear-delts | dumbbell | 10 to 15 |
| mx-assisted-standing-chin-up | Assisted Standing Chin Up | lats | machine | 8 to 12 |
| mx-barbell-bench-front-squat | Barbell Bench Front Squat | quads | barbell | 8 to 12 |
| mx-barbell-bent-arm-pullover | Barbell Bent Arm Pullover | lats | barbell | 10 to 15 |
| mx-cable-close-grip-pulldown | Cable Close Grip Pulldown | lats | cable | 8 to 12 |
| mx-cable-incline-bench-press | Cable Incline Bench Press | chest | cable | 8 to 12 |
| mx-cable-standing-calf-raise | Cable Standing Calf Raise | calves | cable | 10 to 15 |
| mx-cable-tuck-reverse-crunch | Cable Tuck Reverse Crunch | core | cable | 10 to 20 |
| mx-dumbbell-close-grip-press | Dumbbell Close Grip Press | triceps | dumbbell | 8 to 12 |
| mx-machine-kneeling-leg-curl | Machine Kneeling Leg Curl | hamstrings | machine | 10 to 15 |
| mx-machine-seated-calf-press | Machine Seated Calf Press | calves | machine | 8 to 12 |
| mx-barbell-prone-incline-curl | Barbell Prone Incline Curl | biceps | barbell | 10 to 15 |
| mx-cable-front-shoulder-raise | Cable Front Shoulder Raise | delts | cable | 10 to 15 |
| mx-cable-pulldown-biceps-curl | Cable Pulldown Biceps Curl | biceps | cable | 10 to 15 |
| mx-cable-seated-overhead-curl | Cable Seated Overhead Curl | biceps | cable | 10 to 15 |
| mx-dumbbell-lying-elbow-press | Dumbbell Lying Elbow Press | triceps | dumbbell | 8 to 12 |
| mx-dumbbell-seated-calf-raise | Dumbbell Seated Calf Raise | calves | dumbbell | 10 to 15 |
| mx-machine-seated-reverse-fly | Machine Seated Reverse Fly | rear-delts | machine | 10 to 15 |
| mx-assisted-hanging-knee-raise | Assisted Hanging Knee Raise | core | machine | 10 to 20 |
| mx-barbell-decline-bench-press | Barbell Decline Bench Press | chest | barbell | 8 to 12 |
| mx-barbell-lying-preacher-curl | Barbell Lying Preacher Curl | biceps | barbell | 10 to 15 |
| mx-barbell-narrow-stance-squat | Barbell Narrow Stance Squat | quads | barbell | 8 to 12 |
| mx-barbell-seated-good-morning | Barbell Seated Good Morning | hamstrings | barbell | 8 to 12 |
| mx-cable-reverse-grip-pushdown | Cable Reverse Grip Pushdown | triceps | cable | 10 to 15 |
| mx-cable-reverse-preacher-curl | Cable Reverse Preacher Curl | biceps | cable | 10 to 15 |
| mx-cable-straight-arm-pulldown | Cable Straight Arm Pulldown | lats | cable | 8 to 12 |
| mx-dumbbell-bench-seated-press | Dumbbell Bench Seated Press | delts | dumbbell | 8 to 12 |
| mx-dumbbell-lying-hammer-press | Dumbbell Lying Hammer Press | chest | dumbbell | 8 to 12 |
| mx-dumbbell-seated-biceps-curl | Dumbbell Seated Biceps Curl | biceps | dumbbell | 10 to 15 |
| mx-dumbbell-seated-front-raise | Dumbbell Seated Front Raise | delts | dumbbell | 10 to 15 |
| mx-dumbbell-seated-hammer-curl | Dumbbell Seated Hammer Curl | biceps | dumbbell | 10 to 15 |
| mx-dumbbell-stiff-leg-deadlift | Dumbbell Stiff Leg Deadlift | hamstrings | dumbbell | 8 to 12 |
| mx-dumbbell-waiter-biceps-curl | Dumbbell Waiter Biceps Curl | biceps | dumbbell | 10 to 15 |
| mx-machine-decline-chest-press | Machine Decline Chest Press | chest | machine | 8 to 12 |
| mx-machine-incline-chest-press | Machine Incline Chest Press | chest | machine | 8 to 12 |
| mx-cable-standing-hip-extension | Cable Standing Hip Extension | glutes | cable | 10 to 15 |
| mx-dumbbell-decline-bench-press | Dumbbell Decline Bench Press | chest | dumbbell | 8 to 12 |
| mx-dumbbell-incline-bench-press | Dumbbell Incline Bench Press | chest | dumbbell | 8 to 12 |
| mx-dumbbell-standing-calf-raise | Dumbbell Standing Calf Raise | calves | dumbbell | 10 to 15 |
| mx-machine-overhand-triceps-dip | Machine Overhand Triceps Dip | triceps | machine | 8 to 12 |
| mx-machine-seated-hip-abduction | Machine Seated Hip Abduction | glutes | machine | 10 to 15 |
| mx-machine-seated-hip-adduction | Machine Seated Hip Adduction | quads | machine | 10 to 15 |
| mx-barbell-seated-overhead-press | Barbell Seated Overhead Press | delts | barbell | 8 to 12 |
| mx-barbell-straight-leg-deadlift | Barbell Straight Leg Deadlift | hamstrings | barbell | 8 to 12 |
| mx-dumbbell-decline-hammer-press | Dumbbell Decline Hammer Press | chest | dumbbell | 8 to 12 |
| mx-dumbbell-incline-hammer-press | Dumbbell Incline Hammer Press | chest | dumbbell | 8 to 12 |
| mx-dumbbell-seated-lateral-raise | Dumbbell Seated Lateral Raise | side-delts | dumbbell | 10 to 15 |
| mx-dumbbell-seated-shoulder-press | Dumbbell Seated Shoulder Press | delts | dumbbell | 8 to 12 |
| mx-dumbbell-straight-arm-pullover | Dumbbell Straight Arm Pullover | chest | dumbbell | 10 to 15 |
| mx-dumbbell-straight-leg-deadlift | Dumbbell Straight Leg Deadlift | hamstrings | dumbbell | 8 to 12 |
| mx-barbell-lying-triceps-extension | Barbell Lying Triceps Extension | triceps | barbell | 10 to 15 |
| mx-barbell-standing-bradford-press | Barbell Standing Bradford Press | delts | barbell | 8 to 12 |
| mx-dumbbell-seated-bench-extension | Dumbbell Seated Bench Extension | triceps | dumbbell | 10 to 15 |
| mx-cable-kneeling-triceps-extension | Cable Kneeling Triceps Extension | triceps | cable | 10 to 15 |
| mx-dumbbell-lying-triceps-extension | Dumbbell Lying Triceps Extension | triceps | dumbbell | 10 to 15 |
| mx-dumbbell-standing-overhead-press | Dumbbell Standing Overhead Press | delts | dumbbell | 8 to 12 |
| mx-dumbbell-seated-triceps-extension | Dumbbell Seated Triceps Extension | triceps | dumbbell | 10 to 15 |
| mx-dumbbell-decline-triceps-extension | Dumbbell Decline Triceps Extension | triceps | dumbbell | 10 to 15 |
| mx-dumbbell-incline-triceps-extension | Dumbbell Incline Triceps Extension | triceps | dumbbell | 10 to 15 |
| mx-dumbbell-standing-triceps-extension | Dumbbell Standing Triceps Extension | triceps | dumbbell | 10 to 15 |
| mx-wide-grip-pull-up | Wide Grip Pull Up | lats | bodyweight | 8 to 12 |
| mx-wide-hand-push-up | Wide Hand Push Up | chest | bodyweight | 8 to 12 |
| mx-bench-dip-on-floor | Bench Dip on Floor | triceps | bodyweight | 8 to 12 |
| mx-close-grip-chin-up | Close Grip Chin Up | lats | bodyweight | 8 to 12 |
| mx-mixed-grip-chin-up | Mixed Grip Chin Up | lats | bodyweight | 8 to 12 |
| mx-reverse-grip-pull-up | Reverse Grip Pull Up | lats | bodyweight | 8 to 12 |
| mx-shoulder-tap-push-up | Shoulder Tap Push Up | chest | bodyweight | 8 to 12 |
| mx-three-quarter-sit-up | Three Quarter Sit Up | core | bodyweight | 10 to 20 |
| mx-barbell-one-leg-squat | Barbell One Leg Squat | quads | barbell | 8 to 12 |
| mx-barbell-one-arm-snatch | Barbell One Arm Snatch | delts | barbell | 8 to 12 |
| mx-cable-one-arm-pulldown | Cable One Arm Pulldown | lats | cable | 8 to 12 |
| mx-band-stiff-leg-deadlift | Band Stiff Leg Deadlift | hamstrings | band | 8 to 12 |
| mx-dumbbell-one-arm-snatch | Dumbbell One Arm Snatch | full-body | dumbbell | 8 to 15 |
| mx-incline-twisting-sit-up | Incline Twisting Sit Up | core | bodyweight | 10 to 20 |
| mx-smith-machine-toe-raise | Smith Machine Toe Raise | calves | smith | 10 to 15 |
| mx-band-close-grip-pulldown | Band Close Grip Pulldown | lats | band | 8 to 12 |
| mx-smith-machine-hack-squat | Smith Machine Hack Squat | quads | smith | 8 to 12 |
| mx-smith-machine-narrow-row | Smith Machine Narrow Row | upper-back | smith | 8 to 12 |
| mx-smith-machine-sumo-squat | Smith Machine Sumo Squat | glutes | smith | 8 to 12 |
| mx-dumbbell-single-leg-squat | Dumbbell Single Leg Squat | quads | dumbbell | 8 to 12 |
| mx-side-bridge-hip-abduction | Side Bridge Hip Abduction | glutes | bodyweight | 10 to 15 |
| mx-band-straight-leg-deadlift | Band Straight Leg Deadlift | hamstrings | band | 8 to 12 |
| mx-band-vertical-pallof-press | Band Vertical Pallof Press | core | band | 10 to 20 |
| mx-bodyweight-drop-jump-squat | Bodyweight Drop Jump Squat | quads | bodyweight | 8 to 12 |
| mx-hanging-oblique-knee-raise | Hanging Oblique Knee Raise | core | bodyweight | 10 to 20 |
| mx-hanging-straight-leg-raise | Hanging Straight Leg Raise | core | bodyweight | 10 to 20 |
| mx-smith-machine-sprint-lunge | Smith Machine Sprint Lunge | quads | smith | 8 to 12 |
| mx-barbell-single-leg-deadlift | Barbell Single Leg Deadlift | glutes | barbell | 8 to 12 |
| mx-machine-alternate-leg-press | Machine Alternate Leg Press | quads | machine | 8 to 12 |
| mx-band-horizontal-pallof-press | Band Horizontal Pallof Press | core | band | 10 to 20 |
| mx-dumbbell-single-leg-deadlift | Dumbbell Single Leg Deadlift | glutes | dumbbell | 8 to 12 |
| mx-smith-machine-shoulder-press | Smith Machine Shoulder Press | delts | smith | 8 to 12 |
| mx-resistance-band-leg-extension | Resistance Band Leg Extension | quads | band | 10 to 15 |
