# CivicPulse AI

**Report. Resolve. Improve.**

An AI-powered citizen grievance reporting, department-assignment, and resolution-tracking platform. Citizens describe a problem in plain language; AI classifies it, checks for duplicates, recommends a department and priority, and the platform tracks it through resolution and verification.

This repo is a modular monolith: a FastAPI backend (Python), a React + Vite + TypeScript frontend, and PostgreSQL + pgvector for storage, search, and RAG.

Every AI/cloud capability (LLM classification, embeddings, speech-to-text, vision comparison, OAuth identity, blob storage, maps) sits behind a provider interface with a working **mock** implementation, so the full demo loop runs with zero external credentials. Real Azure services (OpenAI, AI Speech, AI Vision, Blob Storage, Maps, Entra External ID) can be swapped in later via `.env` — see `docs/RUNBOOK.md`.

## Status

Pass 1 in progress: repo scaffold, database schema, backend source, frontend scaffold, knowledge base + seed/ingestion scripts. See `docs/RUNBOOK.md` for local setup once available, and the project plan for full scope and what's deferred to later passes.

## Structure

```
backend/     FastAPI app (app/), DB init SQL, Dockerfile
frontend/    React + Vite + TS + Tailwind
knowledge/   RAG source documents (departments, SLA, policies, FAQ, resolution guidelines)
scripts/     seed_data.py, ingest_knowledge.py
docs/        RUNBOOK and reference docs
docker-compose.yml   postgres (pgvector) + backend + frontend
```
