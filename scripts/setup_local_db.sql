-- CivicPulse AI — one-time native PostgreSQL setup (no Docker/pgvector needed).
--
-- Run this ONCE against your existing native PostgreSQL instance, as the
-- postgres superuser (you'll be prompted for its password):
--
--   psql -U postgres -h localhost -f "E:\CivicPulseAI\scripts\setup_local_db.sql"
--
-- It creates the `civicpulse` login role + database (matching the default
-- DATABASE_URL in .env.example: postgresql+psycopg://civicpulse:civicpulse@localhost:5432/civicpulse),
-- applies the schema, and grants the app role full rights on it. Safe to
-- re-run: role/database creation is guarded, and the schema files
-- themselves are the only non-idempotent part (re-running against an
-- already-initialized database will error on existing tables/types --
-- if you need a clean slate, drop the database first: DROP DATABASE civicpulse;).

DO $$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'civicpulse') THEN
      CREATE ROLE civicpulse WITH LOGIN PASSWORD 'civicpulse';
   END IF;
END
$$;

SELECT 'CREATE DATABASE civicpulse OWNER civicpulse'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'civicpulse')\gexec

\c civicpulse

\ir ../backend/db/init/001_schema.sql
\ir ../backend/db/init/002_magic_link.sql

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO civicpulse;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO civicpulse;
GRANT USAGE ON SCHEMA public TO civicpulse;

-- GRANT alone isn't enough: operations like ALTER SEQUENCE ... RESTART
-- (used by scripts/seed_data.py --reset) require actual ownership, not just
-- privileges. The schema above was created by the postgres superuser, so
-- transfer ownership of every table/sequence it created to civicpulse.
DO $$
DECLARE r RECORD;
BEGIN
  FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I OWNER TO civicpulse', r.tablename);
  END LOOP;
  FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER SEQUENCE public.%I OWNER TO civicpulse', r.sequencename);
  END LOOP;
END
$$;

\echo 'CivicPulse AI local database setup complete.'
