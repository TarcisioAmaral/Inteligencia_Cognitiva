"""
DeepSearch Engine V2 — Orquestrador Principal
Coordena todos os scrapers com circuit breaker + rate limiter + qualidade
"""

import os
import uuid
import time
from typing import List, Dict, Optional


DEFAULT_SOURCES = ["youtube", "web", "reddit", "podcast"]
ALL_SOURCES = ["youtube", "web", "reddit", "podcast", "twitter", "instagram", "linkedin"]

# Platform execution order (lower index = higher priority)
SOURCE_PRIORITY = {
    "youtube": 0,
    "web": 1,
    "reddit": 2,
    "podcast": 3,
    "twitter": 4,
    "instagram": 5,
    "linkedin": 6,
}


class DeepSearchEngine:
    """
    Main orchestrator for DeepSearch V2.
    Executes scrapers in priority order with circuit breaker + rate limiter.
    """

    def __init__(self):
        from infrastructure.circuit_breaker import get_circuit_registry
        from infrastructure.rate_limiter import get_rate_limiter
        from checkpoint_store import get_checkpoint_store
        from extraction.quality_scorer import get_quality_scorer

        self._circuit_registry = get_circuit_registry()
        self._rate_limiter = get_rate_limiter()
        self._checkpoint = get_checkpoint_store()
        self._scorer = get_quality_scorer()

    def run(
        self,
        person_name: str,
        sources: Optional[List[str]] = None,
        max_results: int = 50,
        user_cookies: Optional[dict] = None,
        include_identity: bool = True,
    ) -> Dict:
        """
        Execute a full DeepSearch for a person.

        Args:
            person_name: Full name of the person
            sources: List of sources to collect from (default: youtube, web, reddit, podcast)
            max_results: Max total results
            user_cookies: Dict of {platform: "cookie_string"} provided by user
            include_identity: Whether to run identity resolution first

        Returns:
            Dict with results, stats, and job_id
        """
        job_id = str(uuid.uuid4())
        active_sources = sorted(
            sources or DEFAULT_SOURCES,
            key=lambda s: SOURCE_PRIORITY.get(s, 99)
        )

        # Create cookie session manager
        csm = None
        if user_cookies:
            from infrastructure.cookie_session_manager import CookieSessionManager
            csm = CookieSessionManager(user_cookies)

        # Checkpoint
        self._checkpoint.create_job(job_id, person_name, active_sources)
        self._checkpoint.mark_running(job_id)

        stats = {
            "job_id": job_id,
            "person_name": person_name,
            "sources_requested": active_sources,
            "sources_succeeded": [],
            "sources_failed": [],
            "total_items": 0,
            "by_source": {},
            "identity": None,
            "errors": [],
        }

        all_results = []

        # Phase 0: Identity Resolution
        if include_identity:
            identity = self._resolve_identity(person_name)
            stats["identity"] = identity

        # Phase 1: Collect from each source
        for source in active_sources:
            cb = self._circuit_registry.get(source)
            if not cb.can_attempt():
                msg = f"{source}: circuit OPEN (retry in {cb.status().get('retry_in_seconds', '?')}s)"
                print(f"[DeepSearch] Skipping {msg}")
                stats["errors"].append(msg)
                stats["sources_failed"].append(source)
                continue

            try:
                print(f"[DeepSearch] Collecting from: {source}")
                items = self._collect_source(
                    source=source,
                    person_name=person_name,
                    identity=stats.get("identity"),
                    csm=csm,
                    max_results=max_results,
                )

                # Score items
                for item in items:
                    score = self._scorer.score(
                        content=item.get("content", ""),
                        person_name=person_name,
                        source_domain=item.get("source", ""),
                        content_type=item.get("content_type", ""),
                        published_date=item.get("metadata", {}).get("published_at"),
                    )
                    item["quality_score"] = score

                all_results.extend(items)
                stats["by_source"][source] = len(items)
                stats["sources_succeeded"].append(source)
                cb.record_success()
                self._checkpoint.increment_items(job_id, len(items))
                print(f"[DeepSearch] {source}: {len(items)} items collected")

            except Exception as e:
                error_msg = f"{source}: {str(e)}"
                print(f"[DeepSearch] Error in {source}: {e}")
                stats["errors"].append(error_msg)
                stats["sources_failed"].append(source)
                cb.record_failure()
                self._checkpoint.mark_source_failed(job_id, source)

        # Sort by quality score
        all_results = self._scorer.sort_by_quality(all_results)

        # Limit results
        all_results = all_results[:max_results]
        stats["total_items"] = len(all_results)

        self._checkpoint.mark_completed(job_id, len(all_results))

        return {
            "job_id": job_id,
            "person_name": person_name,
            "stats": stats,
            "total_results": len(all_results),
            "results": all_results,
        }

    def _collect_source(
        self,
        source: str,
        person_name: str,
        identity: Optional[Dict],
        csm,
        max_results: int,
    ) -> List[Dict]:
        """Dispatch collection to the appropriate scraper."""

        if source == "youtube":
            from scrapers.youtube_scraper import YouTubeScraperV2
            return YouTubeScraperV2().collect(person_name, max_videos=max_results)

        elif source == "web":
            from scrapers.web_scraper_v2 import WebScraperV2
            return WebScraperV2().collect(person_name, max_results=max_results)

        elif source == "reddit":
            from scrapers.reddit_scraper import RedditScraper
            return RedditScraper().collect(person_name, max_posts=max_results)

        elif source == "podcast":
            from scrapers.podcast_scraper_v2 import PodcastScraperV2
            return PodcastScraperV2().collect(person_name, max_episodes=max_results)

        elif source == "twitter":
            from scrapers.twitter_scraper_v2 import TwitterScraperV2
            handle = identity.get("twitter_handle") if identity else None
            return TwitterScraperV2(cookie_session_manager=csm).collect(
                person_name, twitter_handle=handle, max_tweets=max_results
            )

        elif source == "instagram":
            from scrapers.instagram_scraper_v2 import InstagramScraperV2
            handle = identity.get("instagram_handle") if identity else None
            return InstagramScraperV2(cookie_session_manager=csm).collect(
                person_name, instagram_handle=handle
            )

        elif source == "linkedin":
            from scrapers.linkedin_scraper_v2 import LinkedInScraperV2
            linkedin_url = identity.get("linkedin_url") if identity else None
            return LinkedInScraperV2(cookie_session_manager=csm).collect(
                person_name, linkedin_url=linkedin_url
            )

        else:
            raise ValueError(f"Unknown source: {source}")

    def _resolve_identity(self, person_name: str) -> Optional[Dict]:
        """Resolve person identity via Wikidata SPARQL + DDG fallback."""
        try:
            from identity_resolver import IdentityResolver
            resolver = IdentityResolver()
            identity = resolver.resolve(person_name)
            # Convert dataclass to dict
            return {
                "name": identity.name,
                "twitter_handle": identity.twitter_handle,
                "instagram_handle": identity.instagram_handle,
                "linkedin_url": identity.linkedin_url,
                "youtube_channel_id": identity.youtube_channel_id,
                "youtube_channel_url": identity.youtube_channel_url,
                "personal_site": identity.personal_site,
                "podcast_rss_urls": identity.podcast_rss_urls,
            }
        except Exception as e:
            print(f"[DeepSearch] Identity resolution failed: {e}")
            return None


# Singleton
_engine: Optional[DeepSearchEngine] = None


def get_deepsearch_engine() -> DeepSearchEngine:
    global _engine
    if _engine is None:
        _engine = DeepSearchEngine()
    return _engine
