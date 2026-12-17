# FastAPI backend

The API owns webcam reads, webcam submissions, and database migrations.
Next.js calls it server-to-server using `FASTAPI_URL`; browser CORS is not needed
for this setup.

Dependencies are managed with [uv](https://docs.astral.sh/uv/): they are declared
in `pyproject.toml` and pinned in `uv.lock`. uv creates `.venv/` and installs the
Python version from `.python-version` by itself, so the same commands work on
Windows, macOS and Linux.

## Run locally

Install uv once ([instructions](https://docs.astral.sh/uv/getting-started/installation/)),
then, from the repository root:

```sh
npm run backend:install                  # uv sync: creates .venv and installs everything
cp backend/.env.example backend/.env     # then set DATABASE_URL to a PostgreSQL database
npm run backend:migrate                  # alembic upgrade head
npm run backend:seed                     # sample data
npm run backend:dev                      # http://127.0.0.1:8000, docs at /docs
npm run backend:test                     # pytest (uses an in-memory SQLite, no database needed)
```

The same commands from this directory, without npm:

```sh
uv sync
uv run alembic upgrade head
uv run python -m app.seed
uv run uvicorn app.main:app --reload
uv run pytest
```

Set `FASTAPI_URL=http://127.0.0.1:8000` in the root `.env` and start Next.js
from the repository root with `npm run dev`.

### Backend carbon tracking

CodeCarbon is opt-in and records machine-level estimates for the backend's
startup-to-shutdown interval. To run it locally, set `CODECARBON_ENABLED=true`
in `backend/.env`:

```env
CODECARBON_ENABLED=true
CODECARBON_PROJECT_NAME=pyro-openwebcams-backend
CODECARBON_OUTPUT_DIR=./emissions
CODECARBON_OUTPUT_FILE=emissions.csv
```

Start the backend from the repository root:

```sh
npm run backend:dev
```

The CSV report is written to `backend/emissions/emissions.csv` when Uvicorn
shuts down. Consumption reports are read directly from the CSV by the
Next.js dashboard at `/fr/dashboard`; the backend does not expose carbon
tracking API endpoints. The dashboard also reads the EcoLogits prompt report and
the scraper's CodeCarbon report when available.

These are machine-level estimates; they show hardware energy estimates, but do
not identify which API request or Python function caused them. Keep backend and
scraper measurements separate because they can overlap on the same host.

## Dependencies

```sh
uv add <package>          # runtime dependency
uv add --dev <package>    # test or tooling dependency
```

Commit both `pyproject.toml` and `uv.lock`.

## Migrations

Alembic owns the schema. After changing `app/models.py`:

```sh
uv run alembic revision --autogenerate -m "short description"
uv run alembic upgrade head
```

Review the generated file in `migrations/versions/` before committing it.

A database created by the former Prisma backend already has this schema. Mark it
as up to date once, without recreating its tables:

```sh
uv run alembic stamp head
```

For a new empty database, use `alembic upgrade head` instead. Do not run both
commands on the same database.

The seed command creates missing integration-status rows and 70 sample
webcams. It skips webcam names that already exist.

## Endpoints

- `GET /api/v1/health`: liveness check (does not require the database).
- `GET /api/v1/webcams`: webcams and integration statuses.
- `GET /api/v1/webcams/home`: map data and summary counts.
- `POST /api/v1/webcams`: submits a community webcam for evaluation.
