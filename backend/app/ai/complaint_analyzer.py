"""
LLM-based complaint classification.

MockComplaintAnalyzer is fully self-contained (keyword matching + small
hand-written lexicons) and is the default/demo provider -- it needs no
network access and no API key, and is deterministic so tests/demos are
repeatable.

AzureComplaintAnalyzer is a genuine (if unexercised, since no Azure OpenAI
credentials exist yet) implementation calling an Azure OpenAI chat
completion deployment and parsing a strict JSON response.
"""
import hashlib
import json
import re
from typing import Optional

from app.ai.base import CategoryHint, ClassificationResult, DepartmentHint, KnowledgeChunkHint, LLMProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# --- lightweight lexicons for the mock classifier -----------------------

POSITIVE_WORDS = {
    "thanks", "thank", "great", "good", "happy", "appreciate", "excellent",
    "pleased", "satisfied", "resolved", "quick", "helpful", "well done",
}

NEGATIVE_WORDS = {
    "angry", "furious", "terrible", "awful", "worst", "disgusting", "unacceptable",
    "frustrated", "disappointed", "horrible", "useless", "negligence", "ignored",
    "months", "weeks", "again", "still not", "no action", "fed up", "danger",
    "dangerous", "unsafe", "filthy", "stink", "overflowing",
}

CRITICAL_SAFETY_WORDS = {
    "accident", "dangerous", "unsafe", "electrocution", "electrocuted", "live wire",
    "exposed wire", "fire", "collapse", "collapsed", "gas leak", "explosion",
    "death", "died", "dead body", "injured", "injury", "drowning", "collapsing",
}

HIGH_SAFETY_WORDS = {
    "urgent", "emergency", "child", "children", "kids", "school", "hospital",
    "elderly", "night", "dark", "blind spot", "speeding", "open manhole", "manhole",
}


def _stable_unit_float(s: str) -> float:
    """Deterministic pseudo-random float in [0, 1] derived from a hash of s."""
    digest = hashlib.sha256(s.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def _first_sentence(text: str, max_len: int = 140) -> str:
    text = text.strip()
    if not text:
        return ""
    match = re.search(r"[.!?](\s|$)", text)
    sentence = text[: match.start() + 1] if match else text
    if len(sentence) > max_len:
        sentence = sentence[: max_len - 1].rstrip() + "…"
    return sentence


def _count_keyword_hits(text_lower: str, keywords: list[str]) -> int:
    hits = 0
    for kw in keywords or []:
        kw_lower = kw.lower().strip()
        if kw_lower and kw_lower in text_lower:
            hits += 1
    return hits


def _best_match(text_lower: str, items: list[dict], keyword_field: str = "keywords") -> tuple[Optional[dict], int]:
    best_item: Optional[dict] = None
    best_score = 0
    for item in items:
        score = _count_keyword_hits(text_lower, item.get(keyword_field) or [])
        # also credit a hit if the item's own name appears in the text
        name = (item.get("name") or "").lower().strip()
        if name and name in text_lower:
            score += 1
        if score > best_score:
            best_score = score
            best_item = item
    return best_item, best_score


def _determine_priority(text_lower: str) -> tuple[str, str, str]:
    """Returns (priority, severity, risk_note)."""
    critical_hits = [w for w in CRITICAL_SAFETY_WORDS if w in text_lower]
    high_hits = [w for w in HIGH_SAFETY_WORDS if w in text_lower]

    if critical_hits:
        return "critical", "critical", f"Public-safety keywords detected: {', '.join(sorted(set(critical_hits)))}"
    if len(high_hits) >= 2:
        return "high", "high", f"Multiple risk-elevating keywords detected: {', '.join(sorted(set(high_hits)))}"
    if high_hits:
        return "high", "medium", f"Risk-elevating keyword detected: {high_hits[0]}"
    return "medium", "low", "No safety-critical keywords detected."


def _determine_sentiment(text_lower: str) -> str:
    pos = sum(1 for w in POSITIVE_WORDS if w in text_lower)
    neg = sum(1 for w in NEGATIVE_WORDS if w in text_lower)
    if neg > pos:
        return "negative"
    if pos > neg:
        return "positive"
    return "neutral"


class MockComplaintAnalyzer(LLMProvider):
    def classify(
        self,
        text: str,
        language: str,
        departments: list[DepartmentHint],
        categories: list[CategoryHint],
    ) -> ClassificationResult:
        text = text or ""
        text_lower = text.lower()

        best_category, cat_score = _best_match(text_lower, categories)  # type: ignore[arg-type]
        best_department, dept_score = _best_match(text_lower, departments)  # type: ignore[arg-type]

        department_id = None
        department_name = None
        category_id = None
        category_name = None

        if best_category:
            category_id = best_category.get("id")
            category_name = best_category.get("name")
            # A matched category's own department is more specific than a
            # department matched purely on the complaint text.
            if best_category.get("department_id"):
                department_id = best_category["department_id"]
                department_name = next(
                    (d.get("name") for d in departments if d.get("id") == department_id), department_name
                )

        if department_id is None and best_department:
            department_id = best_department.get("id")
            department_name = best_department.get("name")

        priority, severity, risk = _determine_priority(text_lower)
        sentiment = _determine_sentiment(text_lower)
        summary = _first_sentence(text)

        total_hits = cat_score + dept_score
        hits_scale = min(1.0, total_hits / 4.0)
        raw = 0.65 + _stable_unit_float(text) * 0.30
        confidence = 0.65 + (raw - 0.65) * max(0.3, hits_scale)
        confidence = round(min(0.95, max(0.65, confidence)), 3)

        reasoning = (
            f"Matched {cat_score} category keyword(s) and {dept_score} department keyword(s)."
            if total_hits
            else "No keyword matches found; classification is a low-confidence default."
        )

        return ClassificationResult(
            category_id=str(category_id) if category_id else None,
            category_name=category_name,
            department_id=str(department_id) if department_id else None,
            department_name=department_name,
            priority=priority,
            severity=severity,
            risk=risk,
            sentiment=sentiment,
            summary=summary,
            confidence=confidence,
            provider="mock",
            reasoning=reasoning,
        )

    def answer_question(self, question: str, context_chunks: list[KnowledgeChunkHint]) -> dict:
        if not context_chunks:
            return {
                "answer": "I couldn't find a reliable answer in the CivicPulse knowledge base.",
                "confidence": 0.0,
            }

        top = context_chunks[0]
        quoted = (top.get("content") or "").strip()
        if len(quoted) > 400:
            quoted = quoted[:400].rstrip() + "…"

        answer = f"Based on the CivicPulse knowledge base (demo answer): {quoted}"
        other_titles = [c.get("title", "") for c in context_chunks[1:3] if c.get("title")]
        if other_titles:
            answer += f" (Related: {', '.join(dict.fromkeys(other_titles))}.)"

        confidence = round(min(0.9, 0.55 + 0.08 * len(context_chunks)), 3)
        return {"answer": answer, "confidence": confidence}


class AzureComplaintAnalyzer(LLMProvider):
    """
    Real (if unexercised) Azure OpenAI implementation. Requires
    AZURE_OPENAI_ENDPOINT / AZURE_OPENAI_API_KEY / AZURE_OPENAI_DEPLOYMENT to
    be set; those are empty by default in this demo pass, so this class will
    fail fast on first use and app.ai.factory falls back to the mock
    implementation automatically.
    """

    def __init__(self) -> None:
        if not (settings.AZURE_OPENAI_ENDPOINT and settings.AZURE_OPENAI_API_KEY and settings.AZURE_OPENAI_DEPLOYMENT):
            raise RuntimeError("Azure OpenAI is not configured (missing endpoint/key/deployment).")
        from openai import AzureOpenAI  # local import: optional dependency

        self._client = AzureOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
        )
        self._deployment = settings.AZURE_OPENAI_DEPLOYMENT

    def classify(
        self,
        text: str,
        language: str,
        departments: list[DepartmentHint],
        categories: list[CategoryHint],
    ) -> ClassificationResult:
        dept_list = "\n".join(f"- id={d.get('id')} name={d.get('name')}" for d in departments)
        cat_list = "\n".join(f"- id={c.get('id')} name={c.get('name')} department_id={c.get('department_id')}" for c in categories)

        system_prompt = (
            "You are the CivicPulse AI classification engine for a municipal grievance "
            "platform. Given a citizen's complaint, choose the single best matching "
            "department id and category id from the provided lists (or null if none "
            "fit), a priority (low|medium|high|critical), a sentiment "
            "(negative|neutral|positive), a one-sentence summary, and a confidence "
            "between 0 and 1. Respond with STRICT JSON only, matching this shape: "
            '{"category_id": str|null, "department_id": str|null, "priority": str, '
            '"severity": str, "risk": str, "sentiment": str, "summary": str, "confidence": float}'
        )
        user_prompt = (
            f"Complaint language: {language}\nComplaint text: {text}\n\n"
            f"Available departments:\n{dept_list}\n\nAvailable categories:\n{cat_list}"
        )

        try:
            response = self._client.chat.completions.create(
                model=self._deployment,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            parsed = json.loads(content)
        except Exception:
            logger.exception("Azure OpenAI classification call failed.")
            raise

        department_id = parsed.get("department_id")
        category_id = parsed.get("category_id")
        department_name = next((d.get("name") for d in departments if d.get("id") == department_id), None)
        category_name = next((c.get("name") for c in categories if c.get("id") == category_id), None)

        return ClassificationResult(
            category_id=category_id,
            category_name=category_name,
            department_id=department_id,
            department_name=department_name,
            priority=parsed.get("priority", "medium"),
            severity=parsed.get("severity", "medium"),
            risk=parsed.get("risk", ""),
            sentiment=parsed.get("sentiment", "neutral"),
            summary=parsed.get("summary", _first_sentence(text)),
            confidence=float(parsed.get("confidence", 0.7)),
            provider="azure",
            reasoning="Azure OpenAI classification.",
        )

    def answer_question(self, question: str, context_chunks: list[KnowledgeChunkHint]) -> dict:
        if not context_chunks:
            return {
                "answer": "I couldn't find a reliable answer in the CivicPulse knowledge base.",
                "confidence": 0.0,
            }

        context_text = "\n\n".join(
            f"[{c.get('title')} - {c.get('section')}]\n{c.get('content')}" for c in context_chunks
        )
        system_prompt = (
            "You are CivicAI, the assistant for the CivicPulse civic-grievance platform. "
            "Answer the user's question using ONLY the provided knowledge-base context. "
            "If the context does not contain a reliable answer, say so plainly instead of "
            "guessing. Keep answers concise."
        )
        try:
            response = self._client.chat.completions.create(
                model=self._deployment,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {question}"},
                ],
                temperature=0.2,
            )
            answer = response.choices[0].message.content or ""
        except Exception:
            logger.exception("Azure OpenAI RAG answer call failed.")
            raise
        return {"answer": answer, "confidence": 0.8}
