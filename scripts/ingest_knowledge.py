#!/usr/bin/env python3
"""
ingest_knowledge.py -- Chunk and embed the CivicPulse AI knowledge base
(knowledge/**/*.md) into the `knowledge_documents` / `knowledge_chunks`
tables for RAG retrieval.

Standalone script, talks to Postgres directly via `psycopg` (psycopg 3)
with plain parameterized SQL -- no dependency on backend/app models.

Usage:
    python scripts/ingest_knowledge.py               # incremental (hash-based skip)
    python scripts/ingest_knowledge.py --reingest     # force reprocess every file

Environment:
    DATABASE_URL   Postgres connection string, same convention as
                   scripts/seed_data.py -- defaults to
                       postgresql://civicpulse:civicpulse@localhost:5432/civicpulse
                   and strips a SQLAlchemy-style `+psycopg` / `+psycopg2`
                   driver suffix if present (see `_normalize_dsn()`).

How it works:
    1. Walks knowledge/departments, knowledge/sla, knowledge/policies,
       knowledge/faq, knowledge/resolution_guidelines for *.md files.
       The parent folder name is used directly as the
       `knowledge_category_enum` value (they're the same five names).
    2. For each file, computes a SHA-256 hash of its raw bytes and looks up
       any existing `knowledge_documents` row by `source_path`
       (`knowledge/<category>/<file>.md`, relative to repo root).
         - No existing row -> insert a new document + chunks.
         - Existing row, same hash, no --reingest -> skip entirely.
         - Existing row, different hash (or --reingest passed) -> delete
           the old document (cascades to its chunks via the FK) and
           reinsert fresh.
    3. `title` is taken from the first `# Heading` line in the file, or
       falls back to a title-cased version of the filename.
    4. Content is split into ~500-character chunks with ~50-character
       overlap using a simple whitespace-snapping sliding window (see
       `chunk_text()`) -- no tokenizer library needed for a hackathon-sized
       knowledge base.
    5. Each chunk gets a mock embedding (see `mock_embedding()`) so the
       chunks are immediately usable for vector similarity search without
       needing a live Azure OpenAI embedding deployment.

Requires scikit-learn for the embedding step (see requirements-scripts.txt
at the repo root). This script could not be executed while it was written
(Python was not yet installed in that environment) -- see the final report
for what to double check once Python is available.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

try:
    import psycopg
except ImportError:
    print(
        "ERROR: the 'psycopg' package (psycopg 3) is not installed.\n"
        "Install it with: pip install \"psycopg[binary]\"\n"
        "(see requirements-scripts.txt at the repo root)",
        file=sys.stderr,
    )
    raise

DEFAULT_DSN = "postgresql://civicpulse:civicpulse@localhost:5432/civicpulse"
KNOWLEDGE_CATEGORIES = {"departments", "sla", "policies", "faq", "resolution_guidelines"}
EMBEDDING_MODEL_NAME = "mock-hashing-vectorizer-1536"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

REPO_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = REPO_ROOT / "knowledge"


# ============================================================
# Helpers
# ============================================================

def _normalize_dsn(raw: str) -> str:
    for prefix in ("postgresql+psycopg2://", "postgresql+psycopg://"):
        if raw.startswith(prefix):
            return "postgresql://" + raw[len(prefix):]
    return raw


def get_dsn() -> str:
    raw = os.environ.get("DATABASE_URL", DEFAULT_DSN)
    return _normalize_dsn(raw)


def sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_title(text: str, fallback_stem: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return fallback_stem.replace("_", " ").replace("-", " ").title()


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """
    Simple sliding-window chunker: cuts every `chunk_size` characters but
    extends the cut point forward to the next whitespace so words aren't
    split, then backs up `overlap` characters for the next window's start
    (also whitespace-aware would be nicer, but a plain character backup is
    fine for ~50-char overlaps on prose text).
    """
    text = " ".join(text.split())  # collapse all whitespace/newlines to single spaces
    n = len(text)
    if n == 0:
        return []
    if n <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < n:
        end = min(start + chunk_size, n)
        if end < n:
            while end < n and not text[end].isspace():
                end += 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = end - overlap
        if start < 0:
            start = 0
    return chunks


def mock_embedding(text: str) -> str:
    """
    Mirrors backend/app/ai/embeddings_mock.py's mock embedding approach
    (HashingVectorizer to a fixed 1536-dim space, L2-normalized) so
    knowledge chunk vectors are directly comparable to complaint
    embeddings produced the same way. Duplicated locally on purpose --
    see the module docstring for why. KEEP IN SYNC if the backend's mock
    embedding logic ever changes (feature count, normalization, etc).
    """
    from sklearn.feature_extraction.text import HashingVectorizer

    vectorizer = HashingVectorizer(n_features=1536, alternate_sign=False, norm="l2")
    vec = vectorizer.transform([text]).toarray()[0]
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


# ============================================================
# SQL
# ============================================================

SQL_SELECT_DOCUMENT_BY_PATH = """
SELECT id, content_hash FROM knowledge_documents WHERE source_path = %s
"""

SQL_DELETE_DOCUMENT = "DELETE FROM knowledge_documents WHERE id = %s"

SQL_COUNT_CHUNKS_FOR_DOCUMENT = "SELECT COUNT(*) FROM knowledge_chunks WHERE document_id = %s"

SQL_INSERT_DOCUMENT = """
INSERT INTO knowledge_documents (id, title, category, source_path, content_hash, created_at)
VALUES (%s, %s, %s::knowledge_category_enum, %s, %s, %s)
"""

SQL_INSERT_CHUNK = """
INSERT INTO knowledge_chunks (id, document_id, chunk_index, content, embedding, model_name, token_count, created_at)
VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s, %s)
"""


# ============================================================
# Core
# ============================================================

def find_markdown_files():
    if not KNOWLEDGE_DIR.exists():
        print(f"ERROR: knowledge directory not found at {KNOWLEDGE_DIR}", file=sys.stderr)
        sys.exit(1)
    files = []
    for category_dir in sorted(KNOWLEDGE_DIR.iterdir()):
        if not category_dir.is_dir():
            continue
        category = category_dir.name
        if category not in KNOWLEDGE_CATEGORIES:
            print(f"  (skipping unrecognized knowledge subfolder: {category_dir})")
            continue
        for md_file in sorted(category_dir.glob("*.md")):
            files.append((category, md_file))
    return files


def process_file(cur, category: str, md_file: Path, force_reingest: bool, stats: dict):
    raw_bytes = md_file.read_bytes()
    text = raw_bytes.decode("utf-8")
    content_hash = sha256_of_bytes(raw_bytes)
    source_path = md_file.relative_to(REPO_ROOT).as_posix()
    title = extract_title(text, md_file.stem)

    cur.execute(SQL_SELECT_DOCUMENT_BY_PATH, (source_path,))
    existing = cur.fetchone()

    if existing:
        existing_id, existing_hash = existing
        if not force_reingest and existing_hash == content_hash:
            cur.execute(SQL_COUNT_CHUNKS_FOR_DOCUMENT, (existing_id,))
            (chunk_count,) = cur.fetchone()
            stats["documents_skipped"] += 1
            stats["chunks_skipped"] += chunk_count
            print(f"  SKIP  {source_path} (unchanged, {chunk_count} chunks)")
            return
        # hash changed, or --reingest forced: drop and reinsert
        # (ON DELETE CASCADE on knowledge_chunks.document_id removes its chunks too)
        cur.execute(SQL_DELETE_DOCUMENT, (existing_id,))
        stats["documents_updated"] += 1
        action = "REINGEST" if (existing_hash == content_hash) else "UPDATE"
    else:
        stats["documents_new"] += 1
        action = "NEW"

    document_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    cur.execute(SQL_INSERT_DOCUMENT, (document_id, title, category, source_path, content_hash, now))

    chunks = chunk_text(text)
    for idx, chunk in enumerate(chunks):
        embedding_literal = mock_embedding(chunk)
        token_count = len(chunk.split())  # rough approximation, not a real tokenizer count
        cur.execute(
            SQL_INSERT_CHUNK,
            (uuid.uuid4(), document_id, idx, chunk, embedding_literal, EMBEDDING_MODEL_NAME, token_count, now),
        )
    stats["chunks_created"] += len(chunks)
    print(f"  {action:8s} {source_path} ({len(chunks)} chunks, title=\"{title}\")")


def main():
    parser = argparse.ArgumentParser(description="Chunk and embed the CivicPulse AI knowledge base.")
    parser.add_argument("--reingest", action="store_true",
                         help="force reprocessing of every file regardless of content hash")
    args = parser.parse_args()

    try:
        import sklearn  # noqa: F401
    except ImportError:
        print(
            "ERROR: scikit-learn is required to compute chunk embeddings.\n"
            "Install it with: pip install scikit-learn\n"
            "(see requirements-scripts.txt at the repo root)",
            file=sys.stderr,
        )
        sys.exit(1)

    dsn = get_dsn()
    print(f"Connecting to {dsn.split('@')[-1]} ...")
    print(f"Scanning {KNOWLEDGE_DIR} ...")

    files = find_markdown_files()
    if not files:
        print("No markdown files found under knowledge/. Nothing to do.")
        return

    stats = {
        "documents_new": 0,
        "documents_updated": 0,
        "documents_skipped": 0,
        "chunks_created": 0,
        "chunks_skipped": 0,
    }

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            for category, md_file in files:
                process_file(cur, category, md_file, args.reingest, stats)
        conn.commit()

    print("\nDone.")
    print(f"  documents new:      {stats['documents_new']}")
    print(f"  documents updated:  {stats['documents_updated']}")
    print(f"  documents skipped:  {stats['documents_skipped']} (unchanged)")
    print(f"  chunks created:     {stats['chunks_created']}")
    print(f"  chunks skipped:     {stats['chunks_skipped']} (belong to skipped documents)")


if __name__ == "__main__":
    main()
