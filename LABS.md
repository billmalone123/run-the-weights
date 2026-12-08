# Labs

The rule: every new unfinished feature ships behind a Labs flag. The flag defaults off, and the feature releases to master that way. Bug fixes ship to everyone, with no flag.

How it works (8.63):
- Flags are registered in one place, `LABS_FLAGS` in index.html: name, label, description. Every flag defaults off.
- Check a flag with `labsOn(name)`. It is true only while Labs is unlocked on that device and the flag was switched on there.
- The owner unlocks Labs in Settings: tap the version line 7 times, then enter the passcode. The passcode is checked only by `api/labs.js` against the `LABS_SECRET` environment variable in Vercel. It is never in the client code and never stored on the device.
- Lock Labs in Settings clears the unlock and every flag. A Labs badge shows in the header while any flag is on.
- Storage: `monk_labs_v1` holds `{ v: 1, unlocked, flags }`. Any data a Labs feature keeps goes in keys that start with `monk_labs_`. Labs never changes the shape of data the public app reads.
- Any `api/` endpoint a Labs feature uses must check the `x-labs-secret` header with `labsAllowed(req)` from `api/labs.js`, and answer 404 when it is missing or wrong.
- Every Labs screen and panel needs a working Close or Back.
- Tests: `node labsapi.js` covers the endpoint. `tests/browser/t864_labs.py` covers the unlock and the flags. `RTW_LABS=on` runs any browser test with every flag on.

Registered flag with no behavior yet: `garmin_personal`.

`analytics_debug` (8.83): Labs counts. Counts app open, workout done, share tapped and swap used per day in our own table `rtw_counts` (day, event, n) through `api/count.js`. No name, no workout data, no IP address, no third party. Needs only `DATABASE_URL`; without it the endpoint answers off and nothing changes. Like accounts, it needs the passcode in memory, so it sends nothing after a reload until the passcode is typed again. Settings shows a plain line saying what is counted while the flag is on.

`accounts_backup` (8.82): email code sign in and automatic cloud backup. Its endpoint is `api/account.js`. It needs the Labs passcode on every call; the app keeps the passcode in memory for one visit only and asks again after a reload. State is in `monk_labs_acct_v1`.
