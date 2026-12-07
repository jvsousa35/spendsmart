# Review 4 — Improve and Hand Off

December 6, 2026. Initial self-conducted walkthrough: the student reported the existing user journey worked. No classmate feedback is claimed. A potential retrieval problem was identified during design review: an unfiltered history becomes difficult to navigate as records accumulate.

## Improvement
Search descriptions (case-insensitive for ordinary ASCII text), filter by category, combine filters, see result counts, clear filters, and distinguish an empty history from no matches. Server-side parameterized queries always restrict records to the signed-in user. No database migration is needed.

## Checks
The AI development environment ran `python -m pytest -q`: six tests passed in 1.54 seconds. The new test verifies search, combined filters, category-only filtering, no matches, clear filters, cross-account isolation, a SQL-like search string, login enforcement and retrieval after signing back in. The previous five tests passed again. Student browser retest, actual classmate review and repeat task, keyboard/phone/Lighthouse checks, career research link and hosted CI run are pending. The workflow is supplied but its hosted execution has not been verified.

## Design and handoff
An MVC-inspired separation keeps route/controller and database logic in app.py, presentation in Jinja templates, and styling in CSS. Server-side filters were chosen over client-side filtering to avoid sending unnecessary records to the browser and retain ownership checks in one query. AI helped implement and test the changes; the student should review and repeat the task. See README for setup. GitHub Pages hosts documentation only; run the local app for the demo.
