"""
Identity Resolver V2 — DeepSearch V2
Wikidata SPARQL (primário) + DuckDuckGo fallback + Google API (opcional)
"""

import os
import re
import time
from dataclasses import dataclass, field
from typing import Optional, List, Dict


GOOGLE_API_KEY  = os.getenv("GOOGLE_SEARCH_API_KEY", "")
GOOGLE_CX       = os.getenv("GOOGLE_SEARCH_ENGINE_ID", "")


@dataclass
class PersonIdentity:
    name: str
    twitter_handle: Optional[str] = None
    instagram_handle: Optional[str] = None
    linkedin_url: Optional[str] = None
    youtube_channel_id: Optional[str] = None
    youtube_channel_url: Optional[str] = None
    personal_site: Optional[str] = None
    podcast_rss_urls: List[str] = field(default_factory=list)
    wikidata_id: Optional[str] = None
    source: str = "unknown"


class IdentityResolver:
    """
    Resolves social media handles for a person.
    Strategy: Wikidata SPARQL → DuckDuckGo → Google API (optional)
    """

    def resolve(self, person_name: str) -> PersonIdentity:
        """
        Resolve a person's social media presence.
        Returns PersonIdentity dataclass.
        """
        identity = PersonIdentity(name=person_name)

        # Step 1: Wikidata SPARQL (primary — free, structured)
        wikidata_result = self._query_wikidata(person_name)
        if wikidata_result:
            identity = self._merge_wikidata(identity, wikidata_result)
            identity.source = "wikidata"

        # Step 2: DuckDuckGo site-specific searches for missing data
        identity = self._fill_from_ddg(identity, person_name)

        return identity

    # ─── Wikidata SPARQL ─────────────────────────────────────────────────────

    def _query_wikidata(self, person_name: str) -> Optional[Dict]:
        """Query Wikidata SPARQL endpoint for person's social media accounts."""
        try:
            from SPARQLWrapper import SPARQLWrapper, JSON

            sparql = SPARQLWrapper("https://query.wikidata.org/sparql")
            sparql.addCustomHttpHeader("User-Agent", "DeepSearch/2.0 (contact@project.io)")

            query = f"""
            SELECT ?item ?itemLabel ?twitter ?instagram ?youtube
                   ?linkedin ?website
            WHERE {{
                ?item wdt:P31 wd:Q5.
                ?item rdfs:label "{person_name}"@en.
                OPTIONAL {{ ?item wdt:P2002 ?twitter. }}
                OPTIONAL {{ ?item wdt:P2003 ?instagram. }}
                OPTIONAL {{ ?item wdt:P2397 ?youtube. }}
                OPTIONAL {{ ?item wdt:P6634 ?linkedin. }}
                OPTIONAL {{ ?item wdt:P856 ?website. }}
                SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
            }}
            LIMIT 3
            """

            sparql.setQuery(query)
            sparql.setReturnFormat(JSON)
            results = sparql.query().convert()
            bindings = results.get("results", {}).get("bindings", [])

            if not bindings:
                return None

            r = bindings[0]  # Take first result

            def get_val(key):
                return r.get(key, {}).get("value")

            item_uri = get_val("item") or ""
            wikidata_id = item_uri.split("/")[-1] if item_uri else None

            return {
                "wikidata_id": wikidata_id,
                "twitter":     get_val("twitter"),
                "instagram":   get_val("instagram"),
                "youtube":     get_val("youtube"),
                "linkedin":    get_val("linkedin"),
                "website":     get_val("website"),
            }

        except ImportError:
            print("[IdentityResolver] SPARQLWrapper not installed, skipping Wikidata")
            return None
        except Exception as e:
            print(f"[IdentityResolver] Wikidata SPARQL error: {e}")
            return None

    def _merge_wikidata(self, identity: PersonIdentity, data: Dict) -> PersonIdentity:
        """Merge Wikidata results into PersonIdentity."""
        identity.wikidata_id     = data.get("wikidata_id")
        identity.twitter_handle  = data.get("twitter")
        identity.instagram_handle = data.get("instagram")
        identity.personal_site   = data.get("website")

        if data.get("youtube"):
            ch = data["youtube"]
            identity.youtube_channel_id  = ch
            identity.youtube_channel_url = f"https://www.youtube.com/channel/{ch}"

        if data.get("linkedin"):
            identity.linkedin_url = f"https://www.linkedin.com/in/{data['linkedin']}"

        return identity

    # ─── DuckDuckGo Fallback ─────────────────────────────────────────────────

    def _fill_from_ddg(self, identity: PersonIdentity, person_name: str) -> PersonIdentity:
        """Fill missing handles using DDG site-specific searches."""
        try:
            from .search.duckduckgo_search import get_ddg_search
            ddg = get_ddg_search()

            def first_url(query: str, domain: str) -> Optional[str]:
                results = ddg.search(query, max_results=5)
                for r in results:
                    url = r.get("url", r.get("href", ""))
                    if domain in url:
                        return url
                return None

            if not identity.twitter_handle:
                url = first_url(f'"{person_name}" site:twitter.com', "twitter.com")
                if url:
                    parts = url.rstrip("/").split("/")
                    if len(parts) >= 4:
                        handle = parts[3]
                        if handle and handle not in ("search", "explore", "home"):
                            identity.twitter_handle = handle

            if not identity.instagram_handle:
                url = first_url(f'"{person_name}" site:instagram.com', "instagram.com")
                if url:
                    parts = url.rstrip("/").split("/")
                    end = parts[-1]
                    if end and end not in ("p", "explore", "reels"):
                        identity.instagram_handle = end

            if not identity.linkedin_url:
                url = first_url(f'"{person_name}" site:linkedin.com/in/', "linkedin.com/in/")
                if url:
                    identity.linkedin_url = url

            if not identity.youtube_channel_url:
                url = first_url(f'"{person_name}" site:youtube.com', "youtube.com")
                if url and ("/@" in url or "/channel/" in url or "/user/" in url):
                    identity.youtube_channel_url = url

        except Exception as e:
            print(f"[IdentityResolver] DDG fill error: {e}")

        return identity

    # ─── Backward compatibility ───────────────────────────────────────────────

    def find_person_online(self, person_name: str) -> Dict:
        """Legacy interface — returns dict compatible with old identity_resolver.py."""
        identity = self.resolve(person_name)
        return {
            "twitter_handle": identity.twitter_handle,
            "instagram_handle": identity.instagram_handle,
            "linkedin_url": identity.linkedin_url,
            "youtube_channel": identity.youtube_channel_url,
            "personal_site": identity.personal_site,
            "wikidata_id": identity.wikidata_id,
            "source": identity.source,
        }
