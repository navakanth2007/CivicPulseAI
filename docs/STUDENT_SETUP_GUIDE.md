# CivicPulse AI — Student Setup & Exploration Guide

This guide walks you through setting up **CivicPulse AI** from scratch on any machine and exploring every role in the application — citizen, field officer, and government admin — plus the CivicAI assistant. No cloud accounts or API keys are required: every AI capability runs in a built-in "mock" mode that behaves intelligently without needing Azure credentials.

By the end you will have:
- A local PostgreSQL database with the full schema and realistic demo data
- The FastAPI backend running with AI classification, duplicate detection, smart assignment, SLA tracking, and a RAG-based assistant
- The React frontend running with light/dark themes
- A working end-to-end walkthrough of the citizen → AI → officer → resolution → admin loop

---

## 1. What you'll need

| Tool | Version | Check with |
|---|---|---|
| Python | 3.11 or 3.12 | `python --version` or `py -3.12 --version` (Windows) |
| Node.js | 20+ | `node --version` |
| PostgreSQL | 12 or newer | `psql --version` |
| A terminal | — | PowerShell, Terminal, or bash |

You do **not** need Docker, and you do **not** need any Azure/OpenAI API keys. Everything runs locally against a plain PostgreSQL install, with AI features simulated by deterministic "mock providers" that produce realistic, intelligent-looking output.

If PostgreSQL isn't installed yet, download it from [postgresql.org/download](https://www.postgresql.org/download/) and run the installer. **Remember the password you set for the `postgres` superuser during install** — you'll need it once, in Step 2.

---

## 2. Get the project onto the machine

Copy the whole `CivicPulseAI` project folder onto the new machine (or `git clone` it if it's hosted in a repository). This guide assumes it lives at `CivicPulseAI/` — substitute your actual path wherever you see it below.

---

## 3. Set up the database (one-time)

CivicPulse AI stores everything in PostgreSQL — users, complaints, AI analyses, SLA tracking, and the knowledge base used by the CivicAI assistant. A ready-made script creates the database, its login role, and the full schema in one step.

Open a terminal in the project folder and run:

```
psql -U postgres -h localhost -f "scripts/setup_local_db.sql"
```

You'll be prompted for the `postgres` superuser's password (the one you set when installing PostgreSQL). The script then:

1. Creates a `civicpulse` login role (password `civicpulse`) and a `civicpulse` database, if they don't already exist
2. Loads the full schema — 24 tables covering users, complaints, departments, SLA policies, AI analyses, and the knowledge base
3. Grants the `civicpulse` role ownership of everything it just created

**Verify it worked:**

```
psql -U civicpulse -h localhost -d civicpulse -c "\dt"
```

You should see a list of 24 tables (`users`, `complaints`, `knowledge_chunks`, `departments`, and so on).

> **Why not Docker?** The original design used a Docker container with the `pgvector` Postgres extension for semantic search. To keep setup simple on any machine — no Docker Desktop, no WSL2/Hyper-V requirement — this project instead stores AI embeddings as plain JSON arrays and computes similarity in Python. Functionally identical for a project this size; just fewer moving parts to install.

---

## 4. Set up the backend

The backend is a Python FastAPI application. From the project root:

```
cd backend
python -m venv .venv
```

Activate the virtual environment:

```
# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

Install dependencies:

```
pip install -r requirements.txt
```

Create your environment file (from the **project root**, not inside `backend/`):

```
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Open `.env` and take a look — every AI/cloud capability is controlled independently:

```
LLM_PROVIDER=mock
EMBEDDING_PROVIDER=mock
SPEECH_PROVIDER=mock
VISION_PROVIDER=mock
AUTH_PROVIDER=mock
STORAGE_PROVIDER=mock
MAPS_PROVIDER=mock
```

The defaults work as-is — nothing to change for local exploration.

---

## 5. Load demo data

Still from the project root (with the virtual environment active):

```
python scripts/seed_data.py --volume small --reset
```

This creates a realistic fictional dataset for the city of **Rivermoor**: 8 departments, 8 wards, 18 field officers, 25 citizens, and 80 complaints spread across every status and priority level — including a few intentional near-duplicates (to demonstrate duplicate detection) and some backdated complaints (to demonstrate SLA breach warnings).

Now load the knowledge base that powers the CivicAI assistant:

```
python scripts/ingest_knowledge.py
```

This reads the 15 Markdown documents in `knowledge/` (department responsibilities, SLA policies, FAQs, resolution guidelines), splits them into searchable chunks, and computes embeddings for semantic search.

---

## 6. Run the backend

From `backend/` (with the virtual environment active):

```
uvicorn app.main:app --reload --port 8000
```

Verify it's running:
- `http://localhost:8000/health` → should return `{"status":"ok", ...}`
- `http://localhost:8000/docs` → interactive API documentation (Swagger UI) for all 37 endpoints

Leave this running in its own terminal.

---

## 7. Run the frontend

Open a **new terminal** in the project root:

```
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. You should see the CivicPulse AI landing page.

---

## 8. Explore the application end-to-end

### Logging in

Click **"Continue with Email"**, enter any email address, and click send. Because the app runs in development mode, **the login code is displayed directly on screen** — no real email is sent. Enter the 6-digit code shown and you're in.

Two important things to know:
- **Any email works** for the citizen role — typing your own email auto-creates a fresh citizen account.
- **Officer and admin roles only exist for the pre-seeded accounts below** — a brand-new email always becomes a citizen.

There are also **"Demo shortcuts"** buttons on the login screen for a quick, backend-free preview of each role's UI — useful for a fast look, but they use fake local data, not the real database. For the genuine end-to-end experience (real AI classification, real seeded complaints), use the email login with the accounts below.

### Demo accounts (all use the email-code login above)

| Role | Example email |
|---|---|
| Citizen | `citizen.daniel.malik0@example.com` (or any email you like) |
| Field officer (Roads) | `officer.daniel.larsen7@example.com` |
| Department manager (Roads) | `manager.roads19@example.com` |
| Government admin / Super admin | `superadmin@example.com` |

### Walkthrough 1 — Report an issue as a citizen

1. Log in as a citizen (any email).
2. Click **"+ Report an Issue"**.
3. Type a description, e.g. *"There is a huge pothole near the school on Maple Street and it is dangerous at night."*
4. Watch the AI-confirmation step: it suggests a category (Potholes), department (Roads & Transportation), and priority — escalated to **Critical** because it detected safety language ("dangerous", "school", "night").
5. Confirm and submit. The complaint is immediately classified, checked for duplicates, assigned to the least-loaded available officer in that department, and given an SLA deadline.
6. Open the complaint from **My Reports** — you'll see the AI analysis (with a confidence score), the assigned department, and a live SLA countdown.
7. Try submitting a second, very similarly worded complaint — the system should flag it as a likely duplicate of the first.

### Walkthrough 2 — Resolve it as a field officer

1. Log out, then log in as `officer.daniel.larsen7@example.com` (or whichever officer the complaint above was assigned to — check the complaint detail page as the citizen first).
2. Open your queue and find the complaint.
3. Update its status to "In Progress".
4. Mark it resolved. Because no after-photo was attached, the system will report that the fix **could not be visually verified yet** — this is intentional: the AI's role is assistive, never a rubber stamp. Try attaching a photo first to see a "likely resolved" result instead.

### Walkthrough 3 — Government dashboard

1. Log in as `superadmin@example.com`.
2. Open **Civic Intelligence** — total/open/critical/resolved counts, category and department breakdowns, and SLA performance (on-track / at-risk / breached), all computed from real data.
3. Open **AI Insights** for auto-generated observations like *"14 complaints may breach SLA today"*, computed from actual aggregate queries — never fabricated.
4. Open **Complaints** and **Departments** to browse and filter the full dataset.

### Walkthrough 4 — Ask CivicAI

1. From any role, open **CivicAI**.
2. Try: *"What is the SLA for a pothole?"*, *"Who handles garbage complaints?"*, or *"How do I report a broken streetlight?"*
3. Each answer cites the specific knowledge-base documents it drew from. If it doesn't have a good answer, it says so explicitly rather than guessing — try asking something unrelated (e.g. *"What's the weather tomorrow?"*) to see this in action.

### The theme toggle

Every screen has a light/dark toggle in the header (or sidebar, on the admin view). Try both — dark mode uses a gradient background with glowing accents rather than a flat color scheme.

---

## 9. Understanding the "mock AI" design

No Azure account is needed because every AI/cloud capability sits behind a swappable interface, with a real implementation and a working offline stand-in:

| Capability | What the mock does | What the real version would use |
|---|---|---|
| Complaint classification | Matches complaint text against each department's keyword list; escalates priority when safety language is detected | Azure OpenAI chat completion |
| Semantic search / embeddings | A deterministic hashing-based vectorizer (scikit-learn) | Azure OpenAI embeddings |
| Duplicate detection | Cosine similarity between complaint embeddings, scoped to the same ward/category and a 30-day window | Same algorithm, real embeddings |
| Resolution photo verification | A deterministic score from the uploaded photo, reported honestly as unverified if no after-photo exists | Azure AI Vision |
| Voice reporting | Interface defined, not yet wired to a UI | Azure AI Speech |
| Login | Passwordless 6-digit email code (shown on-screen in dev mode) | Microsoft Entra External ID / Google OAuth |
| File storage | Local disk under `backend/storage_data/` | Azure Blob Storage |

Every capability can be switched to its real Azure implementation independently, by changing one line per capability in `.env` (e.g. `LLM_PROVIDER=azure`) and filling in the corresponding credentials — no code changes required.

---

## 10. Troubleshooting

**`psql` asks for a password I don't know.**
That's the `postgres` superuser password set during PostgreSQL installation, not the `civicpulse` app password (which is always `civicpulse`). If you've genuinely forgotten it, you'll need to reset it via your PostgreSQL installation's documentation — there's no way around this step, since creating a new database and role requires superuser rights.

**"role civicpulse already exists" or the setup script partially fails on a second run.**
The script is safe to re-run for role/database creation, but the schema files themselves are not (they create tables that already exist). If you need a clean slate: `psql -U postgres -h localhost -c "DROP DATABASE civicpulse;"`, then run `setup_local_db.sql` again.

**`ModuleNotFoundError` when running the backend or scripts.**
Make sure the virtual environment is activated (you should see `(.venv)` in your terminal prompt) and that you ran `pip install -r requirements.txt` from inside `backend/`.

**Port 5432 already in use / can't connect to Postgres.**
Something else may already be using PostgreSQL's default port. Confirm PostgreSQL is actually running (on Windows, check the "postgresql-x64-\*" service in Services), and that no other database server is bound to 5432.

**CORS errors in the browser console.**
The backend allows `http://localhost:5173` and `http://127.0.0.1:5173` by default. If you access the frontend at a different address, add it to `CORS_ORIGINS` in `.env` (comma-separated) and restart the backend.

**Frontend loads but every screen shows different data than expected / looks like fake demo content.**
You're likely signed in via a "Demo shortcut" button rather than the real email login — those intentionally bypass the backend. Log out and use the email-code flow instead.

---

## 11. Project structure

```
CivicPulseAI/
  backend/
    app/
      main.py          FastAPI app entry point
      api/v1/          REST endpoints (auth, complaints, officers, dashboard, civicai, ...)
      models/          Database models (SQLAlchemy)
      services/        Business logic (complaint creation pipeline, SLA, assignment, ...)
      ai/              AI providers: classifier, embeddings, duplicate detector, RAG, assignment engine
      auth/            Magic-link and OAuth (mock + real) providers
      storage/         File storage providers (mock + Azure)
    db/init/           SQL schema files
    requirements.txt
  frontend/
    src/
      pages/           One folder per role: citizen/, officer/, admin/, civicai/, auth/
      components/      Shared UI (cards, badges, maps, theme toggle, ...)
      layouts/         Per-role page shells (nav, sidebar)
      contexts/        Auth and theme state
      api/             Typed API client functions
  knowledge/           Markdown source documents for the CivicAI assistant
  scripts/
    setup_local_db.sql   One-time database setup
    seed_data.py         Demo data generator
    ingest_knowledge.py  Knowledge base ingestion for CivicAI
  docs/
    RUNBOOK.md              Developer-oriented run reference
    STUDENT_SETUP_GUIDE.md  This document
```

---

## 12. How a complaint actually flows through the system

```
Citizen describes a problem in plain language
        ↓
AI classifies it (category, department, priority, risk, confidence)
        ↓
System checks for similar recent complaints nearby (duplicate detection)
        ↓
Complaint is auto-assigned to the least-loaded available officer
        ↓
SLA deadline calculated from department + category + priority
        ↓
Officer updates status, attaches before/after photos, resolves
        ↓
AI performs a lightweight photo-based resolution check (advisory, not authoritative)
        ↓
Citizen confirms the fix — or reopens it if the issue persists
        ↓
Admin dashboard reflects updated counts and AI-generated insights in real time
```

---

## 13. What's intentionally not built yet

This is a first working pass, not the full long-term product vision. Deliberately out of scope for now, each with a clean interface ready for a future pass:

- Voice-based reporting (interface exists, no recording UI)
- Real AI Vision resolution comparison (a lightweight mock stands in)
- Multi-language support beyond English
- Real Microsoft Entra / Google OAuth app registrations (the login flow and UI are real; only the identity-provider handshake is simulated)
- Cloud deployment, CI/CD pipelines
- Background job queues (everything currently runs synchronously, which is fine at this data scale)

If you're exploring this as a learning exercise, these are good next features to try implementing yourself against the existing provider-interface pattern.
