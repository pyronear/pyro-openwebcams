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

To prepare all three local emissions reports (backend, scraper and EcoLogits),
run this from the repository root:

```sh
npm run emissions:init
```

It creates missing CSVs with headers only and leaves non-empty reports
untouched. The files are ignored by git.

CodeCarbon is opt-in and records machine-level estimates for the backend's
startup-to-shutdown interval. To run it locally, set `CODECARBON_ENABLED=true`
in `backend/.env`:

```env
CODECARBON_ENABLED=true
CODECARBON_PROJECT_NAME=pyro-openwebcams-backend
CODECARBON_OUTPUT_DIR=./emissions
CODECARBON_OUTPUT_FILE=emissions.csv
CODECARBON_API_KEY=your-personal-codecarbon-api-key
CODECARBON_EXPERIMENT_ID=shared-experiment-id-from-maintainer
```

#### Joining the repository's CodeCarbon project

Ask a repository maintainer for the existing CodeCarbon organization, project,
and experiment to use. The maintainer must also grant your CodeCarbon account
access to that organization/project. The experiment ID is the destination used
by this code. `CODECARBON_PROJECT_NAME` is only a local label; it does not
select the hosted CodeCarbon project.

Each contributor must authenticate with their own CodeCarbon account and API
key. Never share or commit your personal API key. After receiving access, run:

```sh
uv run --directory backend codecarbon login
uv run --directory backend codecarbon config
```

In `codecarbon config`, select the existing organization, project, and
experiment; do not create a new experiment. Copy your own `api_key` and the
shared `experiment_id` from `~/.codecarbon.config` into `backend/.env`. Check
that the experiment ID matches the one supplied by the maintainer. The
credentials file and `.env` are local and must not be committed. CodeCarbon's
default API endpoint is `https://api.codecarbon.io`.

The backend reads these settings from `backend/.env`. The scraper can read the
same values from `~/.codecarbon.config`; when it runs under another user or
container, provide `CODECARBON_API_KEY` and the same
`CODECARBON_EXPERIMENT_ID` in its environment too. Both collectors then send
runs to the same CodeCarbon experiment.

Start the backend from the repository root:

```sh
npm run backend:dev
```

With both credentials set, CodeCarbon sends backend measurements to the
configured experiment on the CodeCarbon dashboard. It also writes
`backend/emissions/emissions.csv` locally when Uvicorn shuts down. The local
Next.js dashboard at `/fr/dashboard` continues to read the CSV; the backend
does not expose carbon tracking API endpoints. The scraper uses the same
CodeCarbon credentials when its tracking is enabled, so both services report
to the configured experiment.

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
