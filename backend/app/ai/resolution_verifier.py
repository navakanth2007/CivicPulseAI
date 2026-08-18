"""
Vision-based "does the after-photo look resolved" check.

MockVisionProvider is fully deterministic (hash-derived) so demos/tests are
repeatable without any real image analysis. AzureVisionProvider is a genuine
(if unexercised) Azure Computer Vision implementation that tags both photos
and scores similarity by tag overlap -- a reasonable, cheap proxy for "the
same location, now visually different/tidier" without needing a bespoke
before/after model.
"""
import hashlib
from typing import Any, Optional

from app.ai.base import VisionProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _stable_unit_float(s: str) -> float:
    digest = hashlib.sha256(s.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


class MockVisionProvider(VisionProvider):
    def compare(self, before_url: Optional[str], after_url: Optional[str]) -> dict[str, Any]:
        if not after_url:
            return {
                "match_score": 0.0,
                "verified": False,
                "notes": "No after-photo was provided, so resolution cannot be verified yet.",
                "provider": "mock",
            }

        seed = f"{before_url or ''}|{after_url}"
        match_score = round(0.70 + _stable_unit_float(seed) * 0.25, 3)  # [0.70, 0.95]
        verified = match_score > 0.75

        if not before_url:
            notes = (
                f"Only an after-photo was supplied (no before-photo to compare against); "
                f"estimated resolution confidence {match_score:.2f} from the after-photo alone."
            )
        elif verified:
            notes = f"After-photo appears to show the issue resolved (similarity/confidence {match_score:.2f})."
        else:
            notes = (
                f"After-photo does not clearly show the issue resolved "
                f"(confidence {match_score:.2f} is below the 0.75 verification threshold)."
            )

        return {"match_score": match_score, "verified": verified, "notes": notes, "provider": "mock"}


class AzureVisionProvider(VisionProvider):
    """
    Requires AZURE_VISION_ENDPOINT / AZURE_VISION_KEY. Tags both photos via
    Azure Computer Vision and scores similarity as the Jaccard overlap of
    their tag sets. Photo URLs must be publicly reachable http(s) URLs for
    Azure to fetch them -- the mock blob storage's local `/media/...` URLs
    are NOT reachable by Azure, so this path is only meaningful once the
    Azure blob storage provider is also enabled.
    """

    def __init__(self) -> None:
        if not (settings.AZURE_VISION_ENDPOINT and settings.AZURE_VISION_KEY):
            raise RuntimeError("Azure Vision is not configured (missing endpoint/key).")
        from azure.cognitiveservices.vision.computervision import ComputerVisionClient
        from azure.cognitiveservices.vision.computervision.models import VisualFeatureTypes
        from msrest.authentication import CognitiveServicesCredentials

        self._client = ComputerVisionClient(
            settings.AZURE_VISION_ENDPOINT, CognitiveServicesCredentials(settings.AZURE_VISION_KEY)
        )
        self._features = [VisualFeatureTypes.tags]

    def _tags_for(self, url: str) -> set[str]:
        result = self._client.analyze_image(url, visual_features=self._features)
        return {t.name.lower() for t in (result.tags or [])}

    def compare(self, before_url: Optional[str], after_url: Optional[str]) -> dict[str, Any]:
        if not after_url:
            return {
                "match_score": 0.0,
                "verified": False,
                "notes": "No after-photo was provided, so resolution cannot be verified yet.",
                "provider": "azure",
            }
        try:
            after_tags = self._tags_for(after_url)
            before_tags = self._tags_for(before_url) if before_url else set()
        except Exception:
            logger.exception("Azure Vision analysis failed.")
            raise

        if before_tags:
            union = before_tags | after_tags
            match_score = round(len(before_tags & after_tags) / len(union), 3) if union else 0.0
        else:
            match_score = 0.5  # no before-photo to compare against; neutral score

        verified = match_score > 0.5
        notes = f"Azure Vision tag overlap similarity: {match_score:.2f}."
        return {"match_score": match_score, "verified": verified, "notes": notes, "provider": "azure"}
