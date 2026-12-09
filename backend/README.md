# FastAPI backend

The API owns webcam reads, webcam submissions, and future database migrations.
Next.js calls it server-to-server using `FASTAPI_URL`; browser CORS is not needed
for this setup.

## Run locally

From this directory:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
# Set DATABASE_URL in .env to a PostgreSQL database.
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --env-file .env
```

Set `FASTAPI_URL=http://127.0.0.1:8000` in the Next.js environment and start
Next.js from the repository root. The API docs are available at `/docs`.

For a database that already has the Prisma migrations applied, mark the current
schema as the Alembic baseline once, without recreating its tables:

```sh
alembic stamp head
```

For a new empty database, use `alembic upgrade head` instead. Do not run both
commands on the same database. The old SQL files in `../prisma/migrations/` are
kept as migration history; Alembic owns schema changes going forward.

The seed command creates missing integration-status rows and the same 70 sample
webcams as the legacy seed. It skips webcam names that already exist.

## Endpoints

- `GET /api/v1/health`: liveness check (does not require the database).

- `GET /api/v1/webcams`: webcams and integration statuses.
- `GET /api/v1/webcams/home`: map data and summary counts.
- `POST /api/v1/webcams`: submits a community webcam for evaluation.
