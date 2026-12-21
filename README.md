# USA Remote IT Jobs Intelligence — MVP

A working starter application for collecting public USA-remote technology jobs, storing them in PostgreSQL, deduplicating records, scoring leads, filtering/searching, and exporting CSV/XLSX.

## Stack
- Frontend: Next.js 15, React, TypeScript
- API: FastAPI, SQLAlchemy 2, Pydantic
- Database: PostgreSQL
- Background collection: Celery + Redis
- Export: CSV + openpyxl
- Sources: RemoteOK public feed, Remotive public API, configurable Greenhouse and Lever public job boards

## Important source limitations
This MVP uses public feeds/APIs and configured public ATS board identifiers. It does **not** scrape logged-in sites or bypass access controls. Indeed, LinkedIn, Glassdoor, ZipRecruiter and similar platforms are not silently scraped; add them only through authorized APIs/feeds or licensed integrations. A source with no reliable original posting date is marked unverified.

## Quick start
1. Install Docker Desktop.
2. Copy `.env.example` to `.env` and set a strong `SECRET_KEY`.
3. Run:

```bash
docker compose up --build
```

4. Open:
   - Web dashboard: http://localhost:3000
   - API docs: http://localhost:8000/docs
   - Health: http://localhost:8000/health

The API creates MVP tables on startup. For production, use Alembic migrations, managed secrets, HTTPS, backups, monitoring, and a proper authentication provider before exposing the service publicly.

## Configure sources
Edit source settings in the dashboard or use `POST /api/sources`. Greenhouse and Lever need public board identifiers:
- Greenhouse: `board_token` is the board slug/token from the public board URL.
- Lever: `board_token` is the company site slug.

Example:

```json
{
  "name": "Example Greenhouse Board",
  "kind": "greenhouse",
  "board_token": "example",
  "enabled": true
}
```

RemoteOK and Remotive are seeded automatically. You can trigger collection with `POST /api/collection/run` or wait for Celery beat (morning/afternoon/evening UTC defaults; configure `COLLECTION_HOURS_UTC`).

## MVP features
- Actual database-backed dashboard metrics
- Job collection from public RemoteOK and Remotive feeds
- Configurable public Greenhouse and Lever boards
- Date verification flags and separate posted/discovered/verified timestamps
- URL + company/title similarity deduplication
- Configurable keyword matching and explainable lead scoring
- Search and filters for dates, remote status, source, category, status, and score
- CSV and Excel export with clickable URLs in XLSX
- Source health, last run status, and collection error logging

## API overview
- `GET /api/dashboard`
- `GET /api/jobs`
- `GET /api/jobs/{id}`
- `PATCH /api/jobs/{id}`
- `POST /api/jobs/{id}/notes`
- `GET/POST/PATCH /api/sources`
- `POST /api/collection/run`
- `GET /api/collection/runs`
- `GET /api/exports/jobs.csv`
- `GET /api/exports/jobs.xlsx`

## Next production milestones
1. Add Alembic migrations and automated test coverage.
2. Add user accounts, tenant isolation, password reset, RBAC and audit logs.
3. Add candidate profile/CV upload and private AI matching.
4. Add application/contact CRM, Kanban and follow-up reminders.
5. Add email/in-app notifications.
6. Add more authorized source adapters and source-specific compliance review.
