# Campus Vizha

Campus event management academic project using Django, Django REST Framework, MySQL, HTML, CSS and JavaScript. Includes student registration, event browsing, organizer and admin interface designs, feedback and certificate workflows.

## SQL evidence
- `database/schema.sql`: schema-only extraction from the original MySQL dump, including keys, constraints and relationships. No original records.
- `database/sample_queries.sql`: new illustrative queries prepared with AI during repository cleanup; review and practice them before presenting them as your own knowledge.
- `campusvizha263/core/models.py` and migrations: original Django database models.

## Local setup (Windows PowerShell)
Use Python 3.12+ and MySQL. Create an empty `campusvizha_db` database and a dedicated database user with permissions on that database.

```powershell
cd campusvizha263
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
$env:DJANGO_DEBUG = "1"
$env:DJANGO_SECRET_KEY = (py -3.12 -c "import secrets; print(secrets.token_urlsafe(48))")
$env:DB_USER = "campusvizha"
$env:DB_PASSWORD = Read-Host "Local database password"
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
.venv\Scripts\python manage.py runserver
```

Open http://127.0.0.1:8000/. Use migrations rather than importing the schema into the same database. The `.env.example` is a reference, not automatically loaded.

## Scope and limitations
This is a sanitized academic portfolio snapshot, not a production-ready application. Payment and unverified SSO are disabled; several privileged API routes are deliberately disabled pending proper authorization and integration testing, so some dashboard actions will not work. Password reset and email flows were originally mock implementations. Do not deploy publicly or use real student data. Python syntax was checked, but Django/MySQL integration and browser flows were not run in the cleanup environment.
