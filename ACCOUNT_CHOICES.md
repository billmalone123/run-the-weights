# Account choices (decided 2026-12-07)

These are final. Each line names the choice and the alternative that was not taken.

1. **Storage: Neon Postgres** from the Vercel Marketplace. One database for users, sign in codes, sessions, snapshots and rate limits (tables prefixed `rtw_`). Alternative not taken: Upstash Redis plus Vercel Blob (two stores).
2. **Email: a dedicated Gmail account over SMTP with an app password**, sent with nodemailer, behind a mail adapter (`api/_mail.js`, one `send()` method) so it can move to Resend later without touching anything else. Alternative not taken for now: Resend with a sending domain (needs a domain).
3. **Vercel plan: Hobby.** Alternative not taken: Pro at $20 a month, needed before the app charges money or carries ads.
4. **Retention: delete on request only.** Delete my account and data removes the user, every session, every snapshot and every sign in code at once. There is no automatic deletion of idle accounts. Alternative not taken: delete accounts idle for 24 months after a warning email.
5. **Conflicts: always ask.** When this phone and the backup differ, the app shows both with their counts and the person picks. The version not picked is saved as a snapshot first. Alternative not taken: newest wins.

Built dark behind the Labs flag `accounts_backup` (off for everyone). Environment variables, all set only in Vercel: `DATABASE_URL`, `SESSION_SECRET`, `APP_URL`, `GMAIL_USER`, `GMAIL_APP_PASSWORD`, `MAIL_FROM`. If any is missing the endpoint answers "off" and the app is unaffected.
