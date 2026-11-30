# SpendSmart — Creative Project Specification (SPEC)

**Course:** IS218-003 · Creative Review 2  
**Checkpoint:** November 26, 2026 · Specification only  
**Status:** Proposed project plan; checkpoint tests are planned.  
**Tagline:** Track your expenses. Understand your spending.

## 1. Project overview
SpendSmart is a personal expense tracking web application for college students and young adults who want to understand their daily spending without connecting a bank account. Users manually record purchases and view their own expense history and monthly category totals. The problem is that small daily purchases can accumulate without people having a clear picture of their spending. The goal is a simple, private record of expenses, not a banking service or financial adviser. The target user is someone with basic web skills who may use either a phone or a computer.

## 2. Scope and requirements
The minimum viable product (MVP) is registration, login/logout, adding and saving an expense, private expense history and updating a user's name and email. A user can enter an expense description, positive dollar amount, category and purchase date. Categories are Food and Dining, Transportation, Shopping, Entertainment, Housing and Utilities, Education, Health and Fitness, and Other. Monthly totals, transaction count, category breakdown, editing and deleting are secondary enhancements. Filtering, CSV export and budget limits are future possibilities. Bank integrations, transfers, receipt scanning, AI advice, multiple currencies and shared accounts are excluded. USD is the only currency. This keeps the required journey small enough to complete and explain.

## 3. User journey and screen plan
| Screen | User action | Expected outcome |
|---|---|---|
| Registration | Enter name, email and password | Account created; signed in |
| Login | Enter registered email and password | Private dashboard appears |
| Dashboard | Select Add expense | Expense form opens |
| Add expense | Enter Groceries, $12.34, Food and Dining, today's date; save | Record is validated and persisted |
| History | Open previously saved expenses | Groceries appears with amount, category and date |
| Account | Change name or email and save | Profile is updated; updated email works on next sign-in |
| Logout | Select Sign out | Private pages require authentication again |

Navigation flow: Register / Sign in → Dashboard → Add expense → Save → Private history → Account → Sign out. Dashboard and history share a clear navigation bar. Empty states tell the user how to create their first expense. On phones, dashboard cards stack and form fields remain readable. The category visualization includes text amounts so meaning does not depend on color.

## 4. User stories and acceptance criteria
| ID | Story | Acceptance criterion |
|---|---|---|
| US-01 | As a new user, I want an account so my expenses are private. | Valid registration creates one account; duplicate email is rejected. |
| US-02 | As a returning user, I want to sign in securely. | Correct credentials open the dashboard; incorrect credentials do not. |
| US-03 | As a student, I want to record a purchase. | Valid details save; negative, blank or invalid inputs are rejected. |
| US-04 | As a user, I want to find previous expenses. | Records persist after logout and login and only belong to me. |
| US-05 | As a user, I want to update my account. | Valid name/email changes persist; duplicate email is rejected. |
| US-06 | As a user, I want to understand spending. | Monthly total equals the sum of my current-month records. |
| US-07 | As a user, I want to correct a mistake. | I can edit or delete only my own expense. |

US-01 through US-05 define the required first slice. US-06 and US-07 are enhancements. Each story has an observable acceptance criterion rather than relying on subjective claims.

## 5. Technical architecture and data flow
Proposed stack: HTML and CSS for semantic, responsive pages; Python/FastAPI for routes and server-side validation; Jinja2 templates for rendering HTML; SQLite for persistent relational storage; Uvicorn for local development; GitHub for source and issues; pytest with FastAPI TestClient for automated checks; Chrome DevTools/Lighthouse for browser measurement. Native HTML progress elements can show category proportions without a chart library. These choices reduce external dependencies and fit a small single-server application. FastAPI replaces the earlier proposed Flask stack because the available development environment supports it; verify course-specific stack requirements before adopting it as final.

A browser submits an HTML form over HTTP locally (HTTPS in any public deployment). The server checks the session and CSRF token, validates inputs, determines the owner from the authenticated session, and sends parameterized SQL to SQLite. SQLite persists records. The server queries records by owner and renders an HTML response or redirects to the history page. The browser never directly reads the database. The database file stays on the server and is excluded from Git. A public static research site can host this SPEC separately from the running application.

## 6. Database design
| Table | Fields | Purpose |
|---|---|---|
| users | id (PK), name, email (unique), password_hash | Identity and account information |
| expenses | id (PK), user_id (FK), description, amount_cents, category, spent_on | Private expense records |
| sessions | token (hashed PK), user_id (nullable FK), csrf, expires | Server-side login state and form protection |

One user can have many expenses; every expense belongs to exactly one user. A foreign key enforces ownership relationships and an owner/date index supports history queries. Store amounts as integer cents, not floating-point numbers, to avoid rounding errors. The date uses ISO format. A database constraint rejects nonpositive amounts; server-side validation also limits length, category, amount and date. Emails are unique and normalized to lowercase.

## 7. Security and privacy
Passwords are salted and hashed using scrypt, never stored in plaintext. Sessions use random opaque tokens, stored as hashes on the server, and HttpOnly/SameSite cookies. Rotate the session when signing in and delete it on logout. Use Secure cookies and HTTPS when hosted publicly. State-changing requests use CSRF tokens and POST. All protected routes require a valid session; read, edit and delete queries constrain both the expense identifier and the authenticated user ID. Return 404 for another user's expense rather than revealing its existence. Parameterized SQL helps prevent SQL injection; HTML templates escape user input. Responses containing private information should not be cached. The application collects name, email and manually entered expense data only; never request bank credentials, card numbers or account balances. Use invented data in screenshots and testing; do not publish the database, session cookies or passwords. Production improvements include login rate limiting, email verification, reauthentication before sensitive changes, account deletion, backups and deployment security review.

## 8. Design pattern comparison
A simple alternative is one large script that combines form HTML, SQL queries, validation and business rules for every page. This is quick initially, but duplicates ownership checks and makes testing and maintenance difficult. SpendSmart will use an MVC-inspired separation: models/data access (SQLite schema and database helper), views (Jinja templates and CSS), and controllers (FastAPI route functions). The model remains lightweight rather than adding an ORM or repository layer for a small project. This makes it easier to test a route, change the interface without changing SQL, and reuse security and validation helpers. The trade-off is a few additional files and conventions; the benefit is clearer responsibilities. It is not a strict, fully separated MVC framework.

## 9. Planned checks
All entries below are **planned for the course checkpoint**; no user/peer/browser test results are claimed here. Any separate developer smoke-test evidence belongs in a later implementation record.

| ID | Planned procedure | Expected result | Status |
|---|---|---|---|
| T01 | Register with a new email; try registering again with the same email. | First succeeds; duplicate rejected. | Planned |
| T02 | Sign out, try wrong password, then correct password. | Wrong password rejected; correct password opens dashboard. | Planned |
| T03 | Add $12.34 Groceries and open history; log out and back in. | Same expense remains in history. | Planned |
| T04 | Submit negative, missing or invalid expense values directly to server. | Invalid record not saved. | Planned |
| T05 | Create users A and B; request A's edit URL and attempt edit/delete as B. | B cannot view A's record; unauthorized mutations fail and A's record remains. | Planned |
| T06 | Open history while signed out; submit a form with an invalid CSRF token. | Redirect to login or deny; invalid token rejected. | Planned |
| T07 | Update account name and email; sign out and sign in using updated email. | Changes persist. | Planned |
| T08 | Add two current-month expenses ($12.34 and $7.66). | Monthly total shows $20.00. | Planned |
| T09 | Use only Tab, Shift+Tab, Enter and arrow keys to complete login, add expense and account update. | Logical order, visible focus, no trap; forms operable without a mouse. | Planned |
| T10 | Use Chrome DevTools at 390×844 and a physical phone if available. | No horizontal page scrolling; text, controls and navigation usable. | Planned |
| T11 | Inspect browser cookies, source and repository; use synthetic data. | No plaintext passwords, exposed session tokens in repository or database file in public site; private session cookie is HttpOnly. | Planned |

Use pytest for T01–T08 and manual browser checks for T09–T11. Record actual date, environment, result, evidence and fix when each check is performed.

## 10. Planned measurement
Measure the dashboard's Largest Contentful Paint (LCP) in Chrome Lighthouse using mobile settings. Target: 2.5 seconds or less under the selected test conditions. Sign in using a synthetic account with ten expenses, run the Lighthouse performance audit three times under the same settings, record the median LCP, browser version and device/emulation settings. Use the result to decide whether to reduce assets or simplify the dashboard. Also inspect Lighthouse accessibility findings; automated results supplement, not replace, the keyboard and phone checks. No measurement result is reported at this checkpoint.

## 11. AI review and scope decision
ChatGPT reviewed the supplied assignment requirements and the proposed SpendSmart concept. It suggested small user stories for registration, authentication, expense recording, history, account updates and spending summaries. It also suggested avoiding bank integrations, using integer cents and checking cross-account access. The student chose the personal expense tracker idea and approved the name SpendSmart. The required journey is prioritized over additional charts or filters. AI helped draft the proposed implementation and documentation; the student must review the technical decisions, confirm the final scope, and be able to explain them. Existing external research sources are not represented as reviewed by AI unless actually provided and checked.

Suggested references to consult and document before submission: FastAPI documentation (https://fastapi.tiangolo.com/), SQLite foreign key documentation (https://www.sqlite.org/foreignkeys.html), OWASP Authorization Cheat Sheet (https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), and Chrome Lighthouse documentation (https://developer.chrome.com/docs/lighthouse/overview/). Record what each source informed after reading it.

## 12. Peer review and revision record — pending
Ask a real classmate to use the planned screen flow: “You just spent $12.34 on groceries. Show how you would sign in, save that expense and find it again. Then show how you would change your email.” Observe without coaching; ask what was confusing and whether the privacy expectation was clear. Switch roles and give feedback on their project. Record observations in a GitHub issue, link the resulting decision or fix, and invite the reviewer to repeat the task. A planned review is not completed feedback.

- Reviewer and date: [add actual details]
- Feedback issue link: [add real GitHub issue URL]
- Observed difficulty or feedback: [add actual observation]
- Revision and reason: [add actual change and link]
- Retest request/result: [record real request and result or pending]

## 13. Project links — pending
- Creative research site / SPEC heading: [publish and add public URL]
- Separate career research site: [add actual URL]
- Source repository: [add actual GitHub URL]
- Peer review issue: [add actual GitHub issue URL]
- Implementation/test evidence: [add later checkpoint links]

Submit the public URL to the SPEC heading on the creative research site in Canvas. Verify that it opens without requesting access. Review 2 does not require a working app or completed test results. Keep the actual peer review and revision record truthful, and replace the pending links before submission where possible.
