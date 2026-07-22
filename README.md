# Meeting Transcript Backend

A REST API over the [Google MISeD](https://github.com/google-research-datasets/MISeD) meeting
transcript dataset, backed by PostgreSQL, with an LLM-generated meeting summary endpoint powered
by OpenAI.

## Overview

On first startup, the backend downloads the official MISeD dataset splits
(`train.jsonl`, `test.jsonl`, `validation.jsonl`) into `DATASET_PATH`, imports every meeting
transcript into PostgreSQL (deduplicated by `meetingId`, since the raw dataset repeats the same  
transcript across many QA records), and exposes it over a REST API. All runtime queries hit  
PostgreSQL only - the JSON/JSONL files are never read again after the initial import.

## Architecture

Clean layered architecture:

- `app/api/` - thin FastAPI routers: request parsing, calling services, response mapping.
- `app/services/` - business logic (pagination, meeting/dialog lookups, OpenAI summarization).
- `app/db/` - SQLAlchemy engine/session, ORM models, and the dataset seed/import logic.
- `app/schemas/` - Pydantic v2 request/response models (SQLAlchemy models are never returned  
directly from an endpoint).
- `app/core/` - settings (env-based config) and domain exceptions.

### Database design

- `**meetings**`: `id`, `meeting_identifier` (unique, from dataset's `meetingId`), `title`  
(nullable - the dataset has no titles), `metadata` (JSON), `created_at`.
- `**dialogs**`: `id`, `dialog_identifier` (unique, synthesized as `"{meeting_identifier}::{turn}"`
since the dataset has no per-turn id), `meeting_id` (FK), `speaker`, `text`, `turn_number`,
`start_time`/`end_time` (nullable — not present in the source data).
- One meeting has many dialogs (1→N), ordered by `turn_number`.

## Folder Structure

```
app/
  api/            # meetings.py, dialogs.py, summary.py
  db/             # database.py, models.py, seed.py
  services/       # meeting_service.py, dialog_service.py, summary_service.py
  schemas/        # meeting.py, dialog.py, summary.py, common.py
  core/           # config.py, exceptions.py
  main.py
alembic/          # migrations
tests/
Dockerfile
docker-compose.yml
requirements.txt
.env.example
```

## Setup

```bash
git clone <this-repo>
cd meeting-summary
cp .env.example .env
# edit .env and set OPENAI_API_KEY
docker compose up --build
```

That's it. On startup the stack will:

1. Start PostgreSQL and wait for its healthcheck.
2. Run Alembic migrations (`alembic upgrade head`).
3. Download the MISeD dataset into `./dataset/mised` (skipped if already present).
4. Import all meetings/dialogs into PostgreSQL (skipped if the `meetings` table already has data).
5. Start FastAPI with Swagger at **[http://localhost:8000/docs](http://localhost:8000/docs)**.

## Environment Variables


| Variable         | Default                                                | Description                              |
| ---------------- | ------------------------------------------------------ | ---------------------------------------- |
| `DATABASE_URL`   | `postgresql+psycopg://mised:mised@postgres:5432/mised` | SQLAlchemy connection string             |
| `OPENAI_API_KEY` | *(required for `/summary`)*                            | OpenAI API key                           |
| `OPENAI_MODEL`   | `gpt-4.1-mini`                                         | OpenAI chat model used for summarization |
| `DATASET_PATH`   | `/dataset/mised`                                       | Where the MISeD `.jsonl` files live      |


## How to Run

```bash
docker compose up --build
```

## How to Stop

```bash
docker compose down
```

Add `-v` to also drop the Postgres data volume (forces a fresh re-import on next start):

```bash
docker compose down -v
```

## How to Rebuild

```bash
docker compose up --build --force-recreate
```

## API Documentation

Swagger UI: **[http://localhost:8000/docs](http://localhost:8000/docs)**
OpenAPI JSON: **[http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)**

### Endpoints

- `GET /meetings?page=1&limit=20` — paginated list of meetings with `dialog_count`.
- `GET /meeting/{id}` — meeting metadata + all its dialogs, ordered by `turn_number`. `404` if not found.
- `GET /dialogs?meeting_id=&speaker=&page=&limit=` — paginated, filterable dialog list.
- `GET /dialog/{id}` — a single dialog. `404` if not found.
- `POST /meeting/{id}/summary` — calls OpenAI to produce an executive summary, key decisions,
action items, and open questions for the meeting's transcript.

### Example curl requests

```bash
# List meetings
curl "http://localhost:8000/meetings?page=1&limit=5"

# Get one meeting with its full transcript
curl "http://localhost:8000/meeting/1"

# List dialogs for a meeting, filtered by speaker
curl "http://localhost:8000/dialogs?meeting_id=1&speaker=Project%20Manager&page=1&limit=10"

# Get a single dialog turn
curl "http://localhost:8000/dialog/1"

# Generate an AI summary for a meeting
curl -X POST "http://localhost:8000/meeting/1/summary"
```

## Running Tests

```bash
docker compose exec backend pytest
```

or locally (with `requirements.txt` installed in a virtualenv):

```bash
pytest
```

Tests use an in-memory SQLite database and a mocked OpenAI client — no network calls or a running
Postgres instance are required.

## Database Migrations

Migrations live in `alembic/`. The `backend` container runs `alembic upgrade head` automatically
on startup. To create a new migration after changing `app/db/models.py`:

```bash
docker compose exec backend alembic revision --autogenerate -m "describe the change"
docker compose exec backend alembic upgrade head
```
## Swagger
<img width="3024" height="1728" alt="image" src="https://github.com/user-attachments/assets/aaf409d7-389b-440f-9306-af26c94b0658" />

## Docker Container
<img width="2522" height="1694" alt="image" src="https://github.com/user-attachments/assets/b8862880-a18f-4cb3-9735-d4124ef7d6df" />


