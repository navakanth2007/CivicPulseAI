-- CivicPulse AI — Pass 1 schema
-- Runs against a plain native PostgreSQL install (12+) -- no pgvector extension
-- required. Embeddings are stored as JSONB float arrays and compared with
-- cosine similarity computed in Python (see backend/app/ai/ and
-- scripts/ingest_knowledge.py), which is plenty fast at this dataset's scale
-- and avoids needing a C build toolchain for a Postgres extension.
-- Safe to re-run manually via IF NOT EXISTS guards where practical;
-- enum/table creation is not idempotent by design (first-boot script).

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================
-- ENUMS
-- ============================================================
CREATE TYPE auth_provider_enum AS ENUM ('email', 'google', 'microsoft');
CREATE TYPE complaint_status_enum AS ENUM (
  'submitted', 'ai_analyzed', 'assigned', 'in_progress',
  'resolved', 'verified', 'closed', 'reopened'
);
CREATE TYPE complaint_priority_enum AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE complaint_source_enum AS ENUM ('web', 'voice');
CREATE TYPE assignment_status_enum AS ENUM ('assigned', 'accepted', 'in_progress', 'completed', 'reassigned');
CREATE TYPE ai_provider_enum AS ENUM ('mock', 'azure');
CREATE TYPE sentiment_enum AS ENUM ('negative', 'neutral', 'positive');
CREATE TYPE duplicate_method_enum AS ENUM ('mock_vector', 'azure_embedding');
CREATE TYPE duplicate_status_enum AS ENUM ('pending_review', 'confirmed', 'rejected');
CREATE TYPE recommendation_type_enum AS ENUM ('department_assignment', 'resolution_guidance', 'duplicate_flag');
CREATE TYPE knowledge_category_enum AS ENUM ('departments', 'sla', 'policies', 'faq', 'resolution_guidelines');
CREATE TYPE sla_status_enum AS ENUM ('on_track', 'at_risk', 'breached', 'met');
CREATE TYPE evidence_type_enum AS ENUM ('before_photo', 'after_photo', 'note');
CREATE TYPE verification_method_enum AS ENUM ('mock', 'azure_vision');

-- ============================================================
-- REFERENCE / IDENTITY
-- ============================================================
CREATE TABLE roles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(50) UNIQUE NOT NULL, -- citizen | field_officer | department_manager | government_admin | super_admin
  description TEXT
);

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email VARCHAR(255) UNIQUE NOT NULL,
  full_name VARCHAR(255) NOT NULL,
  phone VARCHAR(32),
  preferred_language VARCHAR(10) NOT NULL DEFAULT 'en',
  auth_provider auth_provider_enum NOT NULL DEFAULT 'email',
  external_auth_id VARCHAR(255),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_users_email ON users (email);

CREATE TABLE departments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(150) NOT NULL,
  code VARCHAR(30) UNIQUE NOT NULL,
  description TEXT,
  keywords TEXT[] NOT NULL DEFAULT '{}',
  default_sla_hours INT NOT NULL DEFAULT 72,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE user_roles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  role_id UUID NOT NULL REFERENCES roles (id) ON DELETE CASCADE,
  department_id UUID REFERENCES departments (id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (user_id, role_id, department_id)
);
CREATE INDEX idx_user_roles_user_id ON user_roles (user_id);

CREATE TABLE wards (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(150) NOT NULL,
  code VARCHAR(30) UNIQUE NOT NULL,
  city VARCHAR(150) NOT NULL,
  center_lat DOUBLE PRECISION,
  center_lng DOUBLE PRECISION
);

CREATE TABLE officers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL UNIQUE REFERENCES users (id) ON DELETE CASCADE,
  department_id UUID NOT NULL REFERENCES departments (id) ON DELETE CASCADE,
  ward_id UUID REFERENCES wards (id) ON DELETE SET NULL,
  designation VARCHAR(100),
  is_available BOOLEAN NOT NULL DEFAULT TRUE,
  max_active_complaints INT NOT NULL DEFAULT 15,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_officers_department_id ON officers (department_id);
CREATE INDEX idx_officers_ward_id ON officers (ward_id);

CREATE TABLE complaint_categories (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(150) NOT NULL,
  department_id UUID REFERENCES departments (id) ON DELETE SET NULL,
  parent_category_id UUID REFERENCES complaint_categories (id) ON DELETE SET NULL,
  keywords TEXT[] NOT NULL DEFAULT '{}'
);

-- ============================================================
-- COMPLAINT CORE
-- ============================================================
CREATE SEQUENCE complaint_number_seq START 1001;

CREATE TABLE complaints (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_number VARCHAR(30) UNIQUE NOT NULL DEFAULT
    ('CPA-' || to_char(now(), 'YYYY') || '-' || lpad(nextval('complaint_number_seq')::text, 6, '0')),
  citizen_id UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  category_id UUID REFERENCES complaint_categories (id) ON DELETE SET NULL,
  department_id UUID REFERENCES departments (id) ON DELETE SET NULL,
  ward_id UUID REFERENCES wards (id) ON DELETE SET NULL,
  title VARCHAR(255) NOT NULL,
  description TEXT NOT NULL,
  status complaint_status_enum NOT NULL DEFAULT 'submitted',
  priority complaint_priority_enum NOT NULL DEFAULT 'medium',
  location_lat DOUBLE PRECISION,
  location_lng DOUBLE PRECISION,
  location_address TEXT,
  language VARCHAR(10) NOT NULL DEFAULT 'en',
  source complaint_source_enum NOT NULL DEFAULT 'web',
  embedding JSONB, -- 1536-float array (JSON), compared via Python cosine similarity
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  resolved_at TIMESTAMPTZ
);
CREATE INDEX idx_complaints_status ON complaints (status);
CREATE INDEX idx_complaints_department_id ON complaints (department_id);
CREATE INDEX idx_complaints_citizen_id ON complaints (citizen_id);
CREATE INDEX idx_complaints_created_at ON complaints (created_at);

CREATE TABLE complaint_attachments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  file_url TEXT NOT NULL,
  file_type VARCHAR(50),
  uploaded_by UUID REFERENCES users (id) ON DELETE SET NULL,
  is_before_photo BOOLEAN NOT NULL DEFAULT FALSE,
  is_after_photo BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_complaint_attachments_complaint_id ON complaint_attachments (complaint_id);

CREATE TABLE complaint_assignments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  officer_id UUID NOT NULL REFERENCES officers (id) ON DELETE CASCADE,
  assigned_by UUID REFERENCES users (id) ON DELETE SET NULL,
  assignment_reason TEXT,
  status assignment_status_enum NOT NULL DEFAULT 'assigned',
  assigned_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  accepted_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ
);
CREATE INDEX idx_complaint_assignments_complaint_id ON complaint_assignments (complaint_id);
CREATE INDEX idx_complaint_assignments_officer_id ON complaint_assignments (officer_id);

CREATE TABLE complaint_status_history (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  old_status complaint_status_enum,
  new_status complaint_status_enum NOT NULL,
  changed_by UUID REFERENCES users (id) ON DELETE SET NULL,
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_complaint_status_history_complaint_id ON complaint_status_history (complaint_id);

-- ============================================================
-- AI / RAG
-- ============================================================
CREATE TABLE ai_analyses (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  provider ai_provider_enum NOT NULL DEFAULT 'mock',
  suggested_category_id UUID REFERENCES complaint_categories (id) ON DELETE SET NULL,
  suggested_department_id UUID REFERENCES departments (id) ON DELETE SET NULL,
  suggested_priority complaint_priority_enum,
  sentiment sentiment_enum,
  summary TEXT,
  confidence_score NUMERIC(4,3),
  raw_response JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_ai_analyses_complaint_id ON ai_analyses (complaint_id);

CREATE TABLE duplicate_matches (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  matched_complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  similarity_score NUMERIC(4,3) NOT NULL,
  method duplicate_method_enum NOT NULL DEFAULT 'mock_vector',
  status duplicate_status_enum NOT NULL DEFAULT 'pending_review',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_duplicate_matches_complaint_id ON duplicate_matches (complaint_id);

CREATE TABLE ai_recommendations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  recommendation_type recommendation_type_enum NOT NULL,
  content TEXT NOT NULL,
  source_chunks JSONB,
  confidence NUMERIC(4,3),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_ai_recommendations_complaint_id ON ai_recommendations (complaint_id);

CREATE TABLE knowledge_documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title VARCHAR(255) NOT NULL,
  category knowledge_category_enum NOT NULL,
  source_path TEXT NOT NULL,
  content_hash VARCHAR(64) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX idx_knowledge_documents_source_path ON knowledge_documents (source_path);

CREATE TABLE knowledge_chunks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id UUID NOT NULL REFERENCES knowledge_documents (id) ON DELETE CASCADE,
  chunk_index INT NOT NULL,
  content TEXT NOT NULL,
  embedding JSONB, -- 1536-float array (JSON), compared via Python cosine similarity
  model_name VARCHAR(100),
  token_count INT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_knowledge_chunks_document_id ON knowledge_chunks (document_id);

-- ============================================================
-- SLA
-- ============================================================
CREATE TABLE sla_policies (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  department_id UUID REFERENCES departments (id) ON DELETE CASCADE,
  category_id UUID REFERENCES complaint_categories (id) ON DELETE CASCADE,
  priority complaint_priority_enum NOT NULL,
  resolution_hours INT NOT NULL,
  escalation_hours INT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE sla_instances (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL UNIQUE REFERENCES complaints (id) ON DELETE CASCADE,
  sla_policy_id UUID NOT NULL REFERENCES sla_policies (id) ON DELETE CASCADE,
  due_at TIMESTAMPTZ NOT NULL,
  escalated_at TIMESTAMPTZ,
  breached BOOLEAN NOT NULL DEFAULT FALSE,
  status sla_status_enum NOT NULL DEFAULT 'on_track'
);
CREATE INDEX idx_sla_instances_due_at ON sla_instances (due_at);

-- ============================================================
-- RESOLUTION / FEEDBACK
-- ============================================================
CREATE TABLE resolution_evidence (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  officer_id UUID NOT NULL REFERENCES officers (id) ON DELETE CASCADE,
  evidence_type evidence_type_enum NOT NULL,
  file_url TEXT,
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_resolution_evidence_complaint_id ON resolution_evidence (complaint_id);

CREATE TABLE resolution_verifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL REFERENCES complaints (id) ON DELETE CASCADE,
  method verification_method_enum NOT NULL DEFAULT 'mock',
  match_score NUMERIC(4,3),
  verified BOOLEAN NOT NULL DEFAULT FALSE,
  verified_by UUID REFERENCES users (id) ON DELETE SET NULL,
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_resolution_verifications_complaint_id ON resolution_verifications (complaint_id);

CREATE TABLE citizen_feedback (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  complaint_id UUID NOT NULL UNIQUE REFERENCES complaints (id) ON DELETE CASCADE,
  citizen_id UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  comment TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- CROSS-CUTTING
-- ============================================================
CREATE TABLE notifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  type VARCHAR(50) NOT NULL,
  title VARCHAR(255) NOT NULL,
  body TEXT,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  related_complaint_id UUID REFERENCES complaints (id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_notifications_user_id ON notifications (user_id);

CREATE TABLE audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users (id) ON DELETE SET NULL,
  action VARCHAR(100) NOT NULL,
  entity_type VARCHAR(100) NOT NULL,
  entity_id UUID,
  metadata JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_logs_entity ON audit_logs (entity_type, entity_id);

-- ============================================================
-- SEED: fixed roles (not sample data — these are structural)
-- ============================================================
INSERT INTO roles (name, description) VALUES
  ('citizen', 'Reports and tracks civic issues'),
  ('field_officer', 'Resolves assigned complaints in the field'),
  ('department_manager', 'Manages a department''s officers and complaints'),
  ('government_admin', 'Oversees civic operations across departments'),
  ('super_admin', 'Full platform administration');
