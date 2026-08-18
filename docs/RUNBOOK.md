# CivicPulse AI — Local Runbook

This covers Pass 1: the citizen → AI → assignment → officer → resolution → citizen-confirmation → admin-dashboard loop, with every AI/cloud capability running in **mock mode** (no Azure credentials required).

## Prerequisites

- **PostgreSQL** (any 12+ install works — no extensions beyond the built-in `pgcrypto` are required; there is no pgvector dependency, embeddings are stored as JSON and compared in Python).
- **Node.js 20+** (already available in this environment).
- **Python 3.11+** with a working `pip` (needed for the backend and the `scripts/`).
- Docker is NOT required for this pass. `docker-compose.yml` is kept in the repo for later (CI, a teammate's machine, eventual cloud deploy) but everything below runs natively.

## 1. Set up the database (one-time, native Postgres)

Run once against your existing PostgreSQL instance, as the `postgres` superuser (you'll be prompted for its password — this stays local to your terminal):

```
psql -U postgres -h localhost -f "E:\CivicPulseAI\scripts\setup_local_db.sql"
```

This creates the `civicpulse` login role + database (matching `DATABASE_URL` in `.env.example`), applies `backend/db/init/001_schema.sql` and `002_magic_link.sql`, and grants the role full rights on its own database. Verify:

```
psql -U civicpulse -h localhost -d civicpulse -c "\dt"
```

You should see all tables (`users`, `complaints`, `knowledge_chunks`, ...) plus `magic_link_codes`.

To start over, drop and re-run: `psql -U postgres -h localhost -c "DROP DATABASE civicpulse;"` then the setup script again.

<details>
<summary>Alternative: Docker (optional, needs Docker Desktop + WSL2/Hyper-V running)</summary>

```
docker compose up -d postgres
docker exec -it civicpulse-postgres psql -U civicpulse -d civicpulse -c "\dt"
```

Schema loads automatically from `backend/db/init/*.sql` on first boot only — to re-run it, drop the volume first: `docker compose down -v`. Note this binds host port **5433** (not 5432) so it doesn't collide with a native PostgreSQL install.
</details>

## 2. Backend — install and seed

From `backend/`:

```
python -m venv .venv
.venv\Scripts\activate          (Windows)  /  source .venv/bin/activate (macOS/Linux)
pip install -r requirements.txt
copy ..\.env.example ..\.env    (Windows)  /  cp ../.env.example ../.env
```

Edit `.env` at the repo root if needed — defaults (`*_PROVIDER=mock`, `DATABASE_URL` pointing at `localhost:5432`) work as-is against the native Postgres set up in step 1.

Seed demo data (from the repo root, with the venv active and `DATABASE_URL` set — `scripts/` reads the same env var, stripping the SQLAlchemy `+psycopg` suffix automatically):

```
pip install -r requirements-scripts.txt   (only if not already covered by backend/requirements.txt)
python scripts/seed_data.py --volume small --reset
python scripts/ingest_knowledge.py
```

`seed_data.py` prints a per-table row count; `ingest_knowledge.py` prints documents/chunks processed. Both are safe to re-run.

## 3. Run the backend

From `backend/`:

```
uvicorn app.main:app --reload --port 8000
```

Check `http://localhost:8000/health` and the interactive docs at `http://localhost:8000/docs`. Try `GET /api/v1/departments` to confirm seed data is visible.

## 4. Run the frontend

From `frontend/`:

```
npm install
npm run dev
```

Open `http://localhost:5173`. The app works even with the backend down (falls back to mock fixtures), but for the real end-to-end loop, keep the backend running.

## 5. Walk the demo loop

1. Log in via the email flow (in `APP_ENV=development` / mock auth mode, the magic-link code is returned directly in the API response and shown in the UI — no real email is sent) or use the demo role shortcuts on the login screen.
2. As a citizen, submit a new complaint (text description; voice and vision UI are stubbed this pass). Confirm the AI-suggested category/department/priority.
3. Check `/complaints/{id}` — AI analysis badge, SLA countdown, and any duplicate-match flag should be visible.
4. Log in as a seeded officer, see the complaint in the queue, update its status, upload before/after evidence, and resolve it.
5. Back as the citizen, confirm the resolution (or reopen it).
6. Log in as admin — the Civic Intelligence dashboard and AI Insights should reflect the updated counts.
7. Try CivicAI (`/civicai`) with a question like "What is the SLA for a pothole?" — it should answer from the ingested knowledge base and show sources, or say it couldn't find a reliable answer rather than guessing.

## Switching a capability from mock to Azure

Every AI/cloud capability is controlled independently in `.env`:

```
LLM_PROVIDER=azure
EMBEDDING_PROVIDER=azure
SPEECH_PROVIDER=azure
VISION_PROVIDER=azure
AUTH_PROVIDER=azure
STORAGE_PROVIDER=azure
MAPS_PROVIDER=azure
```

Fill in the corresponding Azure credentials in `.env` (see `.env.example` for the full list — OpenAI endpoint/key/deployment, Speech key/region, Vision endpoint/key, Storage connection string, Maps key, Entra/Google OAuth client id/secret). No code changes are required; the `factory.py` in each of `backend/app/ai/`, `backend/app/storage/`, `backend/app/auth/` selects the implementation per capability at runtime. If an Azure call fails at runtime, the underlying operation (e.g. complaint creation) still succeeds — the failure is logged and the result is treated as pending/degraded rather than blocking the citizen.

Note: switching `EMBEDDING_PROVIDER` to `azure` changes the vector space, so previously-ingested `mock`-embedded rows in `complaints`/`knowledge_chunks` won't compare meaningfully against newly-embedded `azure` rows. Re-run `scripts/ingest_knowledge.py --reingest` after switching, and expect duplicate-detection/RAG quality on old rows to need a re-embed too (out of scope to automate this pass).

## Known gaps in this pass

See the project plan for the full list. Notably: voice reporting UI, real AI-vision resolution comparison, full localization, real Entra/Google OAuth app registrations, and Azure deployment are deferred.
