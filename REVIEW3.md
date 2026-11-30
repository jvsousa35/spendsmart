# Review 3 — Integrated Build

## Changes and test evidence
- Added a password change form, current-password verification, password rehashing and session rotation/revocation.
- Added per-account request IDs and a unique database constraint. The request marker and expense insertion share a transaction so a retry does not create another expense.
- Kept the dashboard, server-side SQLite history and ownership checks.
- Automated tests run on November 30, 2026 in the AI development environment using Python 3.13.5 and FastAPI TestClient with a temporary SQLite database. Five tests passed. See REVIEW3_TEST_RESULTS.txt and tests/test_app.py.
- Wrong password: rejected with a generic error; private history redirects to login.
- Second user: private history excludes the first user's expense; direct edit, update and delete requests return 404.
- Expired session: forced database expiry; private GET redirects to login, stale save POST returns 403.
- Repeated request: same request ID submitted twice results in one expense; a new ID permits a separate identical purchase.
- Password change: wrong current password rejected; old password fails and new password signs in.
- Persistence: expense available after logout and login; updated display name appears.

## AI/design experiment
Compared the original direct-insert save handler to an AI-assisted idempotent design. On the original build two identical POSTs each returned 303 and created two matching rows. On the revised build, automated replay of one request ID produces one row. A new request ID permits an intentional second purchase. The latter design was selected because it preserves legitimate repeated purchases while preventing accidental request replay. This is a local server-side experiment, not a peer usability result.

## Next checks
Student should run the app and explain the implementation. Manual keyboard, phone, Lighthouse and classmate walkthrough remain planned. Career research site and peer issue links remain pending unless supplied. A public backend deployment has not been performed. GitHub Pages hosts the research site only. Use synthetic data.
