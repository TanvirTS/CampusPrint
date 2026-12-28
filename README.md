# CampusPrint — full-stack development project

CampusPrint is a UIU campus printing application. This is a working **development MVP**, not a finished production deployment. The original prototype's CSS, colors, glass panels, layout vocabulary, typography and landing-page structure are retained; live screens replace the original fake metrics, example accounts and simulated actions. The untouched extracted prototype is included under `reference/` for visual comparison only. Do not deploy it as a live app.

## Stack
- HTML, CSS, vanilla JavaScript; separate Django-rendered page templates for every original dashboard menu.
- Django 5.2, Django REST Framework, session authentication + CSRF.
- MySQL (configured through environment variables); SQLite for quick local development and automated tests.
- Django migrations are authoritative for schema creation; no real data is preloaded.

## Quick start on Windows (VS Code)
Open the extracted **CampusPrint_FullStack** root folder. Open PowerShell in VS Code.
Install Python 3.11 or 3.12, MySQL Server 8 and Git.

### Option A — quick development with SQLite
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
cd backend
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000/ (not Live Server). The HTML templates and API are served by the same Django server. Use an email as the superuser username; the login screen expects an email. Set a strong password. Admin may also log in at http://127.0.0.1:8000/django-admin/.

If PowerShell activation is blocked, run `.venv\Scripts\python.exe` directly from the project root or use CMD with `.venv\Scripts\activate.bat`. Do not disable system-wide security.

### Option B — real MySQL database
1. Start MySQL Server (or a compatible local MySQL installation). In MySQL Workbench or the mysql CLI, execute `database/setup.sql` as a database administrator. Replace the example database password before executing it. The script creates a database and a limited database user.
2. From project root, copy `.env.example` to `.env` and enter matching credentials. Set `DB_ENGINE=mysql`. Generate a secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"` and set `DJANGO_SECRET_KEY`.
3. Install and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd backend
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

If mysqlclient cannot install, use a supported Python version with an available wheel or install the MySQL client development tools and C compiler appropriate for your OS. Do not use SQLite while claiming you have connected MySQL. Run `python manage.py shell -c "from django.db import connection; print(connection.vendor)"` to confirm `mysql`.

### First real transaction
1. Register a shop and a delivery runner using separate email addresses. Each starts pending.
2. Sign in as admin. Approve both in the relevant management pages.
3. Sign in as shop: configure rates and set availability to Open.
4. Register a student. Enter a real page count, select an available shop, upload a PDF (non-sensitive test document initially), preview price and confirm an order. Cash only.
5. Shop: download authorized PDF, accept, print, mark ready. For pickup: record cash received, then mark delivered.
6. For campus delivery: admin opens Order Management, assigns an approved runner. Runner accepts, confirms pickup, starts delivery and records received cash. Student generates a six-digit OTP in Track Order and shares it at handover. Runner verifies to complete.
7. Student can review a delivered order. View records and update profile using the relevant dashboards.
8. Open separate browser profiles or use logout/login to switch account roles. A session represents one account.

## Project structure
```
CampusPrint_FullStack/
├── frontend/
│   ├── templates/
│   │   ├── base.html / workspace.html
│   │   ├── public/ (landing, login, registration, pending)
│   │   ├── guest/
│   │   ├── student/
│   │   ├── shop/
│   │   ├── runner/
│   │   └── admin/
│   └── static/
│       ├── css/ (original common.css + live.css + role files)
│       └── js/ (common API helpers + public/guest/student/shop/runner/admin)
├── backend/
│   ├── manage.py
│   ├── campusprint/ (settings, urls, template routing)
│   ├── accounts/ (authentication, profiles, permissions)
│   ├── shops/ (shop profile, rates, availability)
│   ├── orders/ (PDF, price, state machine, messages)
│   ├── delivery/ (assignment, pickup, OTP)
│   ├── payments/ (cash payment records)
│   ├── reviews/ (delivered-order ratings)
│   └── operations/ (approval, rules, reports, announcements, support)
├── database/setup.sql
├── docs/ (API, team workflow, implementation status, test output)
├── reference/ (untouched extracted prototype, not live)
├── requirements.txt / requirements-dev.txt
├── .env.example / .gitignore
└── README.md
```

Page HTML templates inherit shared navigation/layout. Dynamic cards, forms and tables live in role JS modules because the supplied prototype itself rendered HTML from JavaScript. Each role CSS extends shared style; shared CSS is not duplicated.

## Verification
```powershell
cd backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```
With SQLite, the included tests exercise CSRF, password hashing, all routes, role isolation, previews, PDF authorization, state transitions, shop pickup, campus delivery, cash collection, OTP and review uniqueness. MySQL must be verified locally with real server credentials; the test runner may need permissions to create/drop a separate test database. A Chromium live smoke test passed student registration, the six-step PDF order and a shop pickup cash-payment lifecycle. All 45 workspace pages loaded without JavaScript or HTTP errors. Pixel-level comparison and complete mobile/accessibility testing remain pending.

## Important production limitations
This is not production-ready. No real payment gateway, email/SMS service, file malware scanning, GPS tracking, payout processing or identity verification. Cash marking records a human confirmation, not bank settlement. Page counts are self-reported; a shop must verify them. PDF magic-byte checks are not full content validation. Before deployment add email/domain verification, rate limiting, upload scanning, backup/retention policies, audit logs, monitoring, HTTPS & secure hosting, transaction/concurrency testing on MySQL, payment reconciliation and accessibility/browser review. Do not use real sensitive documents until these are in place. See docs/implementation-status.md.
