# SpendSmart
A small, local-first web application for manually tracking personal expenses. IS218 creative project.

## Run locally (macOS / Linux)
Open Terminal in this folder and run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Open http://127.0.0.1:8000 in your browser and create an account with made-up details. The database is created automatically. Windows PowerShell activation: `.venv\Scripts\Activate.ps1`.

## Review 2
Open `docs/index.html` for the static SPEC site. Its SPEC heading has anchor `#spec`. The same text is in `docs/SPEC.md`. Publish the root index.html using GitHub Pages (Settings → Pages → Deploy from a branch → main → / (root)); link the actual public page ending in `/#spec`. GitHub Pages serves the documentation, not the Python app. Replace the career site and real peer review placeholders first. Do not claim test results in the Review 2 SPEC; implementation checks are separate.

## Developer checks
Run `python -m pytest -q`. The included integration test uses a temporary database and synthetic accounts. It covers registration, authentication, expense persistence, dashboard total, user isolation, CSRF rejection, invalid input, account updates, edit and delete. Browser keyboard, mobile, Lighthouse, and peer checks have not been performed.

## Architecture
`app.py` contains route controllers, validation, sessions and SQLite access; `templates/page.html` renders server-side views; `static/style.css` provides responsive layout. `tests/test_app.py` is the integration test. No bank data or external APIs. The app creates `spendsmart.db` locally; do not commit it. The research site is separate under `docs/`.

## Deployment limitations
This is a local course prototype, not a production financial product. Public deployment requires HTTPS, `SPENDSMART_SECURE_COOKIE=1`, persistent private storage, login rate limiting, verified email/account recovery and additional security review. Delete actions are immediate; add confirmation before a public release. Do not use actual personal financial information in a classroom demo. No live deployment has been performed.

## Review 3
See REVIEW3.md and REVIEW3_TEST_RESULTS.txt for actual automated checks. Five tests passed on November 30, 2026. The public research page uses #integrated-build. The app runs locally; GitHub Pages does not execute Python.

## Review 4
History supports description search and category filtering. Existing local accounts and expenses are preserved; no schema change is required. Run `python -m pytest -v` from the project root. The GitHub Actions workflow `.github/workflows/tests.yml` runs the same suite on pushes and pull requests using Python 3.11. See REVIEW4.md for checks and pending work. Keep database files and virtual environments out of GitHub.
