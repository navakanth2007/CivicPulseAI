-- CivicPulse AI — additive migration: durable magic-link code storage.
-- Do NOT edit 001_schema.sql; this file is applied after it (docker-entrypoint
-- runs *.sql in filename order). The primary/fast path for magic-link codes
-- during this demo pass is an in-memory store (see app/auth/magic_link.py);
-- this table exists as a durable/audit-friendly fallback and so the ORM has
-- a real table to map onto if the in-memory store is swapped out later.

CREATE TABLE IF NOT EXISTS magic_link_codes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email VARCHAR(255) NOT NULL,
  code VARCHAR(6) NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  consumed BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_magic_link_codes_email ON magic_link_codes (email);
