"""
Identity Resolver — Ponto de Entrada Principal
Recebe um nome e descobre todos os handles/URLs da pessoa em todas as plataformas.
"""

import os
import requests
from dataclasses import dataclass, field


@dataclass
class PersonIdentity:
    name: str
    youtube_channel_id: str | None = None
    youtube_channel_url: str | None = None
    twitter_handle: str | None = None
    linkedin_url: str | None = None
    instagram_handle: str | None = None
    medium_username: str | None = None
    substack_url: str | None = None
    personal_site: str | None = None
    podcast_rss_urls: list[str] = field(default_factory=list)


class IdentityResolver:
    def __init__(self, youtube_api_key: str = None, google_api_key: str = None, google_search_engine_id: str = None):
        self.yt_key = youtube_api_key or os.getenv('YOUTUBE_API_KEY')
        self.google_key = google_api_key or os.getenv('GOOGLE_SEARCH_API_KEY')
        self.google_cx = google_search_engine_id or os.getenv('GOOGLE_SEARCH_ENGINE_ID')

    def resolve(self, name: str) -> PersonIdentity:
        """Resolve a person's name to their social media identities."""
        identity = PersonIdentity(name=name)

        # 1. YouTube Channel
        try:
            identity.youtube_channel_id = self._find_youtube_channel(name)
            if identity.youtube_channel_id:
                identity.youtube_channel_url = f"https://www.youtube.com/channel/{identity.youtube_channel_id}"
        except Exception as e:
            print(f"[IdentityResolver] YouTube lookup failed: {e}")

        # 2. Busca Google para descobrir outros perfis
        if self.google_key and self.google_cx:
            try:
                results = self._google_search(
                    f'{name} site:twitter.com OR site:linkedin.com OR site:instagram.com OR site:medium.com'
                )
                identity = self._parse_social_urls(identity, results)
            except Exception as e:
                print(f"[IdentityResolver] Google Search failed: {e}")

            # 3. Busca por podcast como guest
            try:
                podcast_results = self._google_search(
                    f'{name} podcast RSS site:anchor.fm OR site:spotify.com'
                )
                identity.podcast_rss_urls = self._extract_rss_urls(podcast_results)
            except Exception as e:
                print(f"[IdentityResolver] Podcast search failed: {e}")

        return identity

    def _find_youtube_channel(self, name: str) -> str | None:
        """Find YouTube channel ID by person name."""
        if not self.yt_key:
            return None

        url = 'https://www.googleapis.com/youtube/v3/search'
        params = {
            'part': 'snippet',
            'q': name,
            'type': 'channel',
            'maxResults': 3,
            'key': self.yt_key
        }

        r = requests.get(url, params=params, timeout=10)
        items = r.json().get('items', [])
        return items[0]['id']['channelId'] if items else None

    def _google_search(self, query: str) -> list[dict]:
        """Search Google Custom Search API."""
        if not self.google_key or not self.google_cx:
            return []

        url = 'https://www.googleapis.com/customsearch/v1'
        params = {
            'key': self.google_key,
            'cx': self.google_cx,
            'q': query,
            'num': 10
        }

        r = requests.get(url, params=params, timeout=10)
        return r.json().get('items', [])

    def _parse_social_urls(self, identity: PersonIdentity, results: list[dict]) -> PersonIdentity:
        """Extract social media URLs from Google search results."""
        for item in results:
            link = item.get('link', '')

            if 'twitter.com/' in link or 'x.com/' in link:
                if not identity.twitter_handle:
                    # Extract handle from URL
                    parts = link.rstrip('/').split('/')
                    handle = parts[-1] if parts else None
                    if handle and not handle.startswith(('search', 'hashtag', 'i', 'explore')):
                        identity.twitter_handle = f"@{handle}" if not handle.startswith('@') else handle

            elif 'linkedin.com/in/' in link:
                if not identity.linkedin_url:
                    identity.linkedin_url = link

            elif 'instagram.com/' in link:
                if not identity.instagram_handle:
                    parts = link.rstrip('/').split('/')
                    handle = parts[-1] if parts else None
                    if handle and handle not in ('explore', 'reels', 'stories', 'p'):
                        identity.instagram_handle = handle

            elif 'medium.com/@' in link:
                if not identity.medium_username:
                    parts = link.split('@')
                    if len(parts) > 1:
                        identity.medium_username = parts[1].split('/')[0]

        return identity

    def _extract_rss_urls(self, results: list[dict]) -> list[str]:
        """Extract potential RSS feed URLs from search results."""
        rss_urls = []
        for item in results:
            link = item.get('link', '')
            if 'anchor.fm' in link or 'rss' in link.lower() or 'feed' in link.lower():
                rss_urls.append(link)
        return rss_urls
