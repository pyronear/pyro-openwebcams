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

CodeCarbon is opt-in and measures the FastAPI process from startup to shutdown.
To run it locally, copy the example environment file from the repository root,
then set `CODECARBON_ENABLED=true` in `backend/.env`:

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

While it is running, check that tracking is active and query the latest completed
run or the accumulated totals from another terminal:

```sh
curl http://127.0.0.1:8000/api/v1/carbon
curl "http://127.0.0.1:8000/api/v1/carbon/summary?mode=latest"
curl "http://127.0.0.1:8000/api/v1/carbon/summary?mode=total"
```

The summary only includes completed runs. To finalize the current local run,
stop Uvicorn with `Ctrl+C`; CodeCarbon then writes its measurement to the CSV.
Read that just-finished run directly from the repository root with:

```sh
uv run --directory backend python -c \
  "from emissions.carbon_report import get_carbon_summary; print(get_carbon_summary('latest'))"
```

The CSV report is written to `backend/emissions/emissions.csv`. The
`GET /api/v1/carbon` endpoint reports whether tracking is enabled and active,
and exposes the final emissions in kilograms after shutdown. The tracker covers
the whole backend process lifetime, not an individual request; configure
`DATABASE_URL` as usual if the local run also needs database-backed endpoints.

Use `GET /api/v1/carbon/summary?mode=latest` for the newest completed run or
`GET /api/v1/carbon/summary?mode=total` for totals across all completed CSV
runs. The summary includes emissions, energy, duration, water consumption, and
the estimated CPU/GPU/RAM energy breakdown. `latest` is the default.

These are machine-level estimates; they show which hardware components use
energy, but do not identify which API request or Python function caused it.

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
