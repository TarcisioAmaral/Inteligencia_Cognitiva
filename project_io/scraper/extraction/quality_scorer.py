"""
Quality Scorer — DeepSearch V2
Score 0-100 para conteúdo coletado sobre uma pessoa.
"""

import re
from datetime import datetime, timezone
from typing import Optional


class QualityScorer:
    """
    Scores content quality on a 0-100 scale.
    Factors: length, name presence, recency, source type.
    """

    SOURCE_WEIGHTS = {
        "youtube.com": 15,
        "youtube_transcript": 20,
        "twitter.com": 10,
        "x.com": 10,
        "linkedin.com": 12,
        "instagram.com": 8,
        "reddit.com": 10,
        "podcast": 15,
        "medium.com": 13,
        "substack.com": 13,
        "default": 10,
    }

    def score(
        self,
        content: str,
        person_name: str,
        source_domain: str = "",
        content_type: str = "",
        published_date: Optional[str] = None,
        url: str = "",
    ) -> float:
        """
        Returns quality score from 0 to 100.
        """
        score = 0.0

        # 1. Content length (max 40 points)
        score += self._score_length(content)

        # 2. Name mentions (max 25 points)
        score += self._score_name_presence(content, person_name)

        # 3. Recency (max 20 points)
        score += self._score_recency(published_date)

        # 4. Source quality (max 15 points)
        score += self._score_source(source_domain, content_type)

        return min(round(score, 1), 100.0)

    def _score_length(self, content: str) -> float:
        """Score based on content length (0-40 points)."""
        length = len(content)
        if length < 200:
            return 0
        elif length < 500:
            return 10
        elif length < 1000:
            return 20
        elif length < 3000:
            return 30
        elif length < 8000:
            return 37
        else:
            return 40

    def _score_name_presence(self, content: str, person_name: str) -> float:
        """Score based on how often person name appears (0-25 points)."""
        if not person_name or not content:
            return 0

        content_lower = content.lower()
        name_lower = person_name.lower()
        parts = name_lower.split()

        # Check full name
        full_count = content_lower.count(name_lower)
        # Check last name only (partial credit)
        last_name = parts[-1] if parts else ""
        partial_count = content_lower.count(last_name) if last_name else 0

        if full_count >= 5:
            return 25
        elif full_count >= 3:
            return 20
        elif full_count >= 1:
            return 15
        elif partial_count >= 3:
            return 10
        elif partial_count >= 1:
            return 5
        return 0

    def _score_recency(self, published_date: Optional[str]) -> float:
        """Score based on content recency (0-20 points)."""
        if not published_date:
            return 10  # Unknown date → neutral

        try:
            # Try common date formats
            for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%B %d, %Y", "%d/%m/%Y"):
                try:
                    pub = datetime.strptime(published_date[:20], fmt)
                    break
                except ValueError:
                    continue
            else:
                return 10  # Can't parse → neutral

            now = datetime.now()
            days_old = (now - pub).days

            if days_old <= 90:
                return 20  # < 3 months
            elif days_old <= 365:
                return 17  # < 1 year
            elif days_old <= 730:
                return 13  # < 2 years
            elif days_old <= 1825:
                return 8   # < 5 years
            else:
                return 4   # > 5 years

        except Exception:
            return 10

    def _score_source(self, domain: str, content_type: str) -> float:
        """Score based on source domain/type (0-15 points)."""
        domain_lower = domain.lower()

        for known_domain, weight in self.SOURCE_WEIGHTS.items():
            if known_domain in domain_lower:
                return min(weight, 15)

        # Content type bonus
        if content_type in ("interview", "transcript"):
            return 14
        elif content_type in ("podcast", "video"):
            return 13
        elif content_type in ("article", "news"):
            return 11

        return self.SOURCE_WEIGHTS["default"]

    def filter_by_quality(self, items: list, min_score: float = 20.0) -> list:
        """Filter items that meet minimum quality threshold."""
        return [item for item in items if item.get("quality_score", 0) >= min_score]

    def sort_by_quality(self, items: list) -> list:
        """Sort items by quality score descending."""
        return sorted(items, key=lambda x: x.get("quality_score", 0), reverse=True)


# Singleton
_scorer: QualityScorer = None


def get_quality_scorer() -> QualityScorer:
    global _scorer
    if _scorer is None:
        _scorer = QualityScorer()
    return _scorer
