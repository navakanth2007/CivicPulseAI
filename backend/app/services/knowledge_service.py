"""
Knowledge-base ingestion for the admin `/rag/ingest` endpoint.

There is a second, independent ingestion path -- the standalone
`scripts/ingest_knowledge.py` -- which talks to Postgres directly via
psycopg rather than importing this module (deliberately: it was written to
run with zero dependency on `backend/app` being importable). Both read the
SAME on-disk knowledge base at the repo root (`knowledge/<category>/*.md`,
category subfolder matching a `knowledge_category_enum` value) and use the
same `source_path`/content-hash convention (`knowledge/<category>/<file>.md`
relative to the repo root), so running either one is equivalent and running
both is safe -- whichever runs second just sees everything already
up to date and skips it. Keep any future ingestion logic changes
(chunk size, embedding model) mirrored in both places if they matter for
retrieval quality.

If the `knowledge/` directory doesn't exist or is empty, a small built-in
fallback knowledge base is ingested instead, so CivicAI has something real
to answer from even in a checkout that's missing the knowledge docs.
"""
import hashlib
import os
from pathlib import Path
from typing import Optional, Union

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.factory import get_embedding_provider
from app.core.config import settings
from app.core.logging import get_logger
from app.models.enums import KnowledgeCategory
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument

logger = get_logger(__name__)

CHUNK_SIZE = 800
CHUNK_OVERLAP = 120

# Repo root's knowledge/ directory (backend/app/services/../../.. == repo root)
DEFAULT_KNOWLEDGE_DIR = Path(__file__).resolve().parents[3] / "knowledge"

_BUILTIN_DOCS: list[dict] = [
    {
        "source_path": "builtin://faq/what-is-civicpulse.md",
        "title": "What is CivicPulse AI",
        "category": KnowledgeCategory.faq,
        "content": (
            "CivicPulse AI is a civic-grievance platform. Citizens report issues such as "
            "potholes, garbage collection, streetlight outages, water leakage, or unsafe public "
            "infrastructure. Each complaint is automatically classified by category, department, "
            "and priority, checked for duplicates against recent nearby reports, and routed to "
            "the right department. Field officers resolve complaints and upload before/after "
            "photos as evidence; citizens then confirm the fix or reopen it if the issue "
            "persists."
        ),
    },
    {
        "source_path": "builtin://faq/how-to-file-a-complaint.md",
        "title": "How to file a complaint",
        "category": KnowledgeCategory.faq,
        "content": (
            "To file a complaint, sign in (via a magic link sent to your email, or a connected "
            "Google/Microsoft account), then submit a short description of the issue along with "
            "its location. The system automatically suggests a category, department, and "
            "priority using AI, and flags it if a very similar complaint was already reported "
            "nearby in the last 30 days. You can track your complaint's status and full timeline "
            "at any time from your dashboard."
        ),
    },
    {
        "source_path": "builtin://sla/how-sla-works.md",
        "title": "How SLA timelines work",
        "category": KnowledgeCategory.sla,
        "content": (
            "Every complaint gets a Service Level Agreement (SLA) instance once its department "
            "and priority are known. The due date is calculated from the most specific matching "
            "SLA policy (department + category + priority), falling back to a department-level "
            "policy, and finally to the department's own default_sla_hours if no policy row "
            "exists at all. A complaint's SLA status is 'on_track' while there is ample time "
            "left, becomes 'at_risk' once it is within the policy's escalation window of its due "
            "date, and 'breached' if the due date passes before resolution."
        ),
    },
    {
        "source_path": "builtin://policies/resolution-verification.md",
        "title": "Resolution verification policy",
        "category": KnowledgeCategory.resolution_guidelines,
        "content": (
            "When a field officer marks a complaint resolved, they should upload a before-photo "
            "and must upload an after-photo. The system runs an automated visual check comparing "
            "the two photos to estimate whether the issue looks resolved; this is an assistive, "
            "not authoritative, check -- it never blocks an officer from resolving a complaint. "
            "The citizen who filed the complaint has the final say: they can confirm the "
            "resolution and leave a rating, or reopen the complaint if the issue was not "
            "actually fixed."
        ),
    },
    {
        "source_path": "builtin://departments/overview.md",
        "title": "Departments overview",
        "category": KnowledgeCategory.departments,
        "content": (
            "Complaints are routed to municipal departments such as Roads & Infrastructure, "
            "Sanitation & Waste Management, Water Supply & Drainage, Electricity & Street "
            "Lighting, and Public Safety. Each department has a default SLA and a list of "
            "keywords used (together with each complaint category's own keywords) by the AI "
            "classifier to suggest the right department for a new complaint. Department "
            "managers and admins can always review and override any AI-suggested assignment."
        ),
    },
]


def _chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = " ".join(text.split())
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _load_disk_documents(source_dir: Path) -> list[dict]:
    docs: list[dict] = []
    if not source_dir.exists() or not source_dir.is_dir():
        return docs

    for path in sorted(source_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".md", ".txt"):
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            logger.exception("Could not read knowledge file %s", path)
            continue
        if not content:
            continue

        category_name = path.parent.name.lower()
        try:
            category = KnowledgeCategory(category_name)
        except ValueError:
            category = KnowledgeCategory.faq

        title = path.stem.replace("_", " ").replace("-", " ").strip().title() or path.name
        docs.append(
            {
                "source_path": str(path.relative_to(source_dir.parent)).replace(os.sep, "/"),
                "title": title,
                "category": category,
                "content": content,
            }
        )
    return docs


def ingest_knowledge_base(db: Session, source_dir: Optional[Union[str, Path]] = None) -> dict:
    """
    Ingests (or re-ingests, if content changed) every knowledge document into
    `knowledge_documents` / `knowledge_chunks`. Commits at the end. Safe to
    call repeatedly -- unchanged documents (matched by source_path + content
    hash) are skipped rather than re-embedded.
    """
    directory = Path(source_dir) if source_dir else DEFAULT_KNOWLEDGE_DIR
    docs = _load_disk_documents(directory)
    used_builtin = False
    if not docs:
        docs = _BUILTIN_DOCS
        used_builtin = True

    embedding_provider = get_embedding_provider()
    documents_processed = 0
    documents_skipped = 0
    chunks_created = 0

    for doc in docs:
        content_hash = hashlib.sha256(doc["content"].encode("utf-8")).hexdigest()
        existing = db.execute(
            select(KnowledgeDocument).where(KnowledgeDocument.source_path == doc["source_path"])
        ).scalar_one_or_none()

        if existing is not None and existing.content_hash == content_hash:
            documents_skipped += 1
            continue

        if existing is not None:
            db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == existing.id))
            existing.content_hash = content_hash
            existing.title = doc["title"]
            existing.category = doc["category"]
            document = existing
        else:
            document = KnowledgeDocument(
                title=doc["title"],
                category=doc["category"],
                source_path=doc["source_path"],
                content_hash=content_hash,
            )
            db.add(document)
            db.flush()  # populate document.id for the chunks below

        for idx, chunk_text in enumerate(_chunk_text(doc["content"])):
            try:
                embedding = embedding_provider.embed(chunk_text)
            except Exception:
                logger.exception(
                    "Embedding failed for chunk %d of %s; storing chunk without an embedding.",
                    idx,
                    doc["source_path"],
                )
                embedding = None
            db.add(
                KnowledgeChunk(
                    document_id=document.id,
                    chunk_index=idx,
                    content=chunk_text,
                    embedding=embedding,
                    model_name=f"{settings.EMBEDDING_PROVIDER}-embedding",
                    token_count=len(chunk_text.split()),
                )
            )
            chunks_created += 1

        documents_processed += 1

    db.commit()
    logger.info(
        "Knowledge ingestion complete: %d processed, %d skipped (unchanged), %d chunks created.",
        documents_processed,
        documents_skipped,
        chunks_created,
    )
    return {
        "documents_processed": documents_processed,
        "documents_skipped": documents_skipped,
        "chunks_created": chunks_created,
        "used_builtin_fallback": used_builtin,
        "source_dir": str(directory),
    }
