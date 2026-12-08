# Cloud backup design

Status: decisions made on 2026-12-07 (see ACCOUNT_CHOICES.md) and built dark in 8.82 behind the Labs flag accounts_backup. Written on 2026-11-30 against master 8.43 (c903bde); the sections below are the original design, with the decided changes noted.

Goal: automatic backup with no manual export. A user signs in once with an email link, and the app saves their data in the background.

## The 5 decisions you need to make

1. **Storage.** Recommended: Neon Postgres from the Vercel Marketplace, one database for users, login links, sessions and snapshots. The other choice is Upstash Redis plus Vercel Blob, which means two stores.
2. **Email sender.** Decided: a dedicated Gmail account over SMTP with an app password, behind a mail adapter so it can move to Resend later. Original recommendation: Resend, with your own sending domain. That needs a domain you control. If you have none, the first step is buying one, for example runtheweights.app.
3. **Vercel plan.** Hobby is for non commercial use only. If the app will ever charge money or carry ads, move to Pro ($20 a month) before launch.
4. **Retention of deleted accounts.** Decided: delete on request only. An account deletion removes everything at once. Idle accounts are not deleted automatically.
5. **When this device and the cloud differ, who wins by default.** Recommended: always ask (the plan below). The other choice is "newest wins", which is simpler but can lose a week of sets when a phone clock is wrong.

## Accounts and environment variables you create yourself

Never paste any of these into chat or into a file in the repo. Set them only in the Vercel dashboard, under Project, Settings, Environment Variables.

| Where | What you do | Environment variable it creates or needs |
|---|---|---|
| Vercel Marketplace | Add Neon Postgres to the runtheweights project | `DATABASE_URL` (Vercel adds it for you) |
| Google | Create a dedicated Gmail account, turn on 2 Step Verification, create an app password | `GMAIL_USER`, `GMAIL_APP_PASSWORD` |
| Vercel dashboard | The sender shown in emails, for example `Run the Weights <that address>` | `MAIL_FROM` |
| Vercel dashboard | Generate a long random value yourself (for example `openssl rand -hex 32` in your own terminal) | `SESSION_SECRET` |
| Vercel dashboard | The site address, for links in emails | `APP_URL` (https://runtheweights.vercel.app) |

## 1. What exists today

* `api/` has three Vercel functions: `meal.js` and `barcode.js` (Food, locked off by `api/_food.js`) and `strava.js`. Each is a plain Node function, POST only, JSON in and out, with secrets read from Vercel environment variables. There is no `package.json`, so no npm packages are installed; the functions use only built in `fetch`.
* Every route is POST on purpose: `sw.js` only intercepts GET, so API calls never touch the service worker cache. Sync must follow the same rule.
* `vercel.json` only rewrites `/monk-mode/*` and turns off caching for `sw.js` and `manifest.json`.
* Deploys: every push to GitHub builds a preview; master is production at runtheweights.vercel.app.
* All user data is in `localStorage` on the device. `exportData()` writes one JSON file with every key (sessions, maxes, week, notes, warm ups, block history, settings and more). `navigator.storage.persist()` is already requested.
* On iPhone, Safari and the Home Screen app have separate storage. The same person can have two different copies.

Sync adds one npm package (`@neondatabase/serverless`), which means adding a `package.json`. Everything else uses built in Node (`crypto`, `zlib`, `fetch`).

## Storage and cost

A real backup (the block test fixture, ten weeks of a four day split) is 76 KB as JSON and 4.4 KB gzipped. Assume 300 KB raw and 30 KB gzipped for a heavy user after a year. Ten snapshots is about 300 KB per user.

| Users | Stored | Neon | Resend | Vercel functions | Total a month |
|---|---|---|---|---|---|
| 10 | 3 MB | free tier | free tier | Hobby, free | $0 |
| 100 | 30 MB | free tier | free tier | Hobby, free | $0 |
| 1000 | 300 MB | free tier (0.5 GB) | free tier (3,000 emails a month) | Hobby, or Pro if commercial | $0, or $20 on Pro |

Assumes about 10 uploads a user a day and a sign in email only when a session expires (every 90 days) or on a new device. 1000 users is about 300,000 function calls a month, well inside the included amount. Check the current prices on each site before you decide; they change.

## 2. Data model

```
users       id uuid, email text unique (lowercased), created_at, last_seen_at
login_links id, email, token_hash bytea, created_at, expires_at, used_at, ip_hash
sessions    id, user_id, token_hash bytea, created_at, last_used_at, device_label
snapshots   id, user_id, created_at, client_version bigint, schema_version int,
            app_version text, counts jsonb, bytes int, body bytea (gzip of the export JSON)
```

* One backup record per user is the newest row in `snapshots`. The body is exactly what Settings Export produces, plus `syncVersion` (a millisecond timestamp set on the device when the data last changed).
* Keep the last 10 snapshots per user. Each upload deletes the oldest beyond 10 in the same transaction.
* Size cap: 2 MB raw JSON per upload, checked on the device and again on the server. Over the cap the server answers 413 and the app shows "Backup too large. Export a file from Settings." That should never happen with real use.
* `counts` holds weeks, sets and lifts so the app can show "Saved: 9 weeks, 412 sets, 18 lifts" without unpacking the body.

## 3. Sign in

* Passwordless. The user types an email, the server sends a link: `APP_URL/#signin=<token>`. Opening it signs in that copy of the app.
* The token is 32 random bytes, single use, valid 15 minutes. Only its SHA 256 hash is stored.
* After use the server issues a session token (32 random bytes, hash stored), valid 90 days and renewed on each use. The app keeps it in `localStorage` under its own key and never puts it in a backup or export.
* The link sign in on iPhone: the email link opens Safari, not the Home Screen app. So the email also shows a 6 digit code, and the app has a "Type the code" box. The code is single use, 15 minutes, 5 tries, hashed.
* Rate limits (in Postgres, no extra service): 3 links per email per hour, 10 per IP per hour, 5 wrong codes per link, 60 uploads per session per hour.
* No passwords, no names, no profile.

Abuse cases and answers:

| Case | Answer |
|---|---|
| Someone enters another person's email over and over | Per email and per IP limits. The email says "If you did not ask for this, ignore it." |
| Guessing the 6 digit code | 5 tries per link, then the link dies |
| Stolen session token | 90 day expiry, "Sign out everywhere" in Settings deletes all sessions |
| Huge uploads to fill the database | 2 MB cap, 60 uploads an hour, 10 snapshots kept |
| Using the sender to spam | Only the fixed sign in template is ever sent, never user text |
| Enumerating which emails have accounts | Same answer and timing whether or not the email exists |
| Leaked database | Tokens and codes are hashed; data is workout logs, not payment or health records, but see Privacy |

## 4. Sync rules

* Upload after each DONE, on `visibilitychange` to hidden when online, and 30 seconds after the last logged set.
* Offline: mark "changed since last upload" and try again on the next `online` event or app open. Only the latest state is queued, not every change.
* Every upload carries `syncVersion` and the `baseVersion` the device last saw from the cloud. The server refuses (409) when the cloud is newer than `baseVersion`, so an old device can never overwrite newer cloud data.
* Never overwrite local data with older cloud data. Download only replaces local data after the user agrees.
* When this device and the cloud both have data and they differ (a 409, or first sign in on a device that already has data), ask once:
  "This phone and your backup are different. Use backup (9 weeks, 412 sets) or Keep this phone (7 weeks, 350 sets)."
  The version not picked is stored as a snapshot first, so nothing is lost.
* First sign in with local data uploads it as snapshot 1 (see Migration).

## 5. Settings screen

* Signed out: "Back up automatically" with Sign in.
* Signed in: Signed in as name@example.com, Last saved 2 minutes ago, Save now, Sign out, Sign out everywhere, Delete my account and data.
* Delete my account and data asks once in plain words, then deletes the user, every session and every snapshot in one transaction. Local data stays on the device.
* Export backup and Restore stay exactly as they are.

## 6. When to ask people to sign in

* After the first finished workout, once, with Sign in and Not now. Not on first open.
* The install notice and the Get the app page stay.

## 7. Privacy

What is stored: email address, workout data from the export (lifts, sets, weights, reps, notes, body weight if logged, run logs, settings), when it was saved, and a hashed IP for rate limits only.

Where: Neon Postgres (region you pick, choose US East to match Vercel). Sign in emails are sent from a dedicated Gmail account.

Retention: the last 10 snapshots. Deleted at once on Delete my account. Nothing is deleted automatically (decision 4).

Draft privacy page text:

> Run the Weights keeps your training on your phone. If you turn on backup, a copy is saved on our server so you can get it back on a new phone.
>
> What we keep: your email address and your training data, the same as the file Export backup makes. We keep your last 10 saves.
>
> What we do not keep: passwords, payment details, contacts or location. We do not sell or share your data, and we do not use it for ads.
>
> Who handles it: Vercel runs the app, Neon stores the data, and a Gmail account sends the sign in email.
>
> Delete it: Settings, Delete my account and data. Everything on our server is gone at once. What is on your phone stays.
>
> Questions: [support email].

What you would be responsible for: being the data controller for people's email addresses and training notes (notes can hold health details), answering deletion and access requests, telling users if there is a breach, keeping the privacy page true, and the terms of Vercel, Neon and Resend. If you have users in the EU or UK, GDPR applies; in California, CCPA may apply above its size limits. This is not legal advice.

## 8. Threats, tests and build steps

Threats and mitigations: covered under Abuse cases, plus HTTPS only, CORS limited to `APP_URL`, POST only routes, no secrets in `index.html`, parameterized SQL only, a schema check of every upload before it is stored, and no logging of bodies or tokens.

Test plan:
* Unit: token hash and expiry, code tries, rate limits, 409 on stale base, 413 over cap, 10 snapshot pruning, delete removes everything.
* Browser: upload after DONE, offline then online, two devices with different data shows the choice, the not picked copy becomes a snapshot, old backup files still import, a new backup imports in the previous build.
* Restore test on real data (below).

Build plan, one phone test per step:
1. `package.json`, Neon added, one `api/sync.js` route that answers "ok". Phone test: nothing changes in the app.
2. Sign in by email link and code, Settings shows Signed in as. Phone test: sign in on Safari and on the Home Screen app.
3. Save now button uploads, Last saved shows. Phone test: Save now, check Last saved.
4. Automatic upload after DONE, on close and after logging. Phone test: log a workout, watch Last saved.
5. Restore on a new device and the "different data" choice. Phone test: the restore test below.
6. Delete my account and data, Sign out everywhere. Phone test: delete, then sign in again and see an empty backup.
7. Sign in prompt after the first finished workout and the migration card. Phone test: fresh install.

## 9. Estimate

About 6 to 8 Claude Code sessions: one each for steps 1 to 2, 3 to 4, 5, 6 to 7, plus one or two for tests and fixes and one for the privacy page and copy.

## 10. Migration of people who only have local data

* Detect local data: any non empty `monk_sessions_v1`. Count weeks (distinct plan weeks with a set), sets (every set slot and Quick Log), lifts (distinct exercise ids). The same counts go into `counts`.
* First sign in: build the export, parse it back, check `schema_version` and that the counts match, upload as snapshot 1, then show "Saved: 9 weeks, 412 sets, 18 lifts." Local data is never deleted after an upload.
* Both this device and the cloud have data: the Sync rules choice. The copy not picked becomes a snapshot.
* Data in both Safari and the Home Screen copy on one iPhone: each copy signs in on its own. The second one to sign in gets the choice. The card says which copy is which: "This is the Home Screen app" or "This is Safari".
* The prompt card: people with 2 or more weeks of data see it on app open, once, with Not now; it returns once a week until they sign in or tap Do not ask again. Everyone else sees it after their first finished workout.
* Stale cached versions: the service worker already reloads to the newest build when it is safe (8.43). Sync only appears after that reload. The server rejects uploads without an `app_version` it knows, so an old build cannot write.
* Restore test you can run on your own data: sign in, Save now, note the counts in Settings, export a file as a safety copy, clear the site data in Safari settings, open the app, sign in, choose Use backup, compare the counts and open three old workouts.
* Fallback: Export backup and Restore stay in Settings for good.
* Rollout: you and two friends for two weeks, then ten people for two weeks, then everyone. Each stage only moves on with zero lost sets reported.
