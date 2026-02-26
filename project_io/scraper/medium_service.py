"""
Medium / Substack Service — RSS + Scraping
RSS simples para coletar artigos de Medium e Substack.
"""

import requests
import feedparser


class MediumService:
    def collect_articles(self, username: str, person_id: str = None, platform: str = 'medium') -> list[dict]:
        """
        Collect articles from Medium or Substack via RSS.

        Args:
            username: Medium username (without @) or Substack subdomain
            person_id: Person ID for tracking
            platform: 'medium' or 'substack'
        """
        if platform == 'medium':
            rss_url = f'https://medium.com/feed/@{username}'
        elif platform == 'substack':
            rss_url = f'https://{username}.substack.com/feed'
        else:
            rss_url = username  # Allow custom RSS URL

        return self.collect_from_rss(rss_url, person_id, platform)

    def collect_from_rss(self, rss_url: str, person_id: str = None, platform: str = 'blog') -> list[dict]:
        """Collect articles from any RSS feed."""
        try:
            feed = feedparser.parse(rss_url)
        except Exception as e:
            print(f"[MediumService] RSS parse failed for {rss_url}: {e}")
            return []

        articles = []
        for entry in feed.entries:
            # Get full text from RSS content or summary
            raw_text = ''
            if hasattr(entry, 'content') and entry.content:
                raw_text = entry.content[0].get('value', '')
            elif hasattr(entry, 'summary'):
                raw_text = entry.summary or ''

            # Strip HTML tags for clean text
            raw_text = self._strip_html(raw_text)

            if not raw_text or len(raw_text) < 50:
                # Try to fetch full article
                link = entry.get('link', '')
                if link:
                    raw_text = self._fetch_article_text(link)

            if not raw_text:
                continue

            articles.append({
                'person_id': person_id,
                'source_type': 'blog',
                'source_url': entry.get('link', rss_url),
                'title': entry.get('title', 'Untitled'),
                'author': entry.get('author', ''),
                'raw_text': raw_text,
                'metadata': {
                    'title': entry.get('title'),
                    'published': entry.get('published'),
                    'platform': platform,
                    'rss_url': rss_url,
                    'tags': [tag.get('term', '') for tag in entry.get('tags', [])],
                    'collected_via': 'rss_feed'
                }
            })

        return articles

    def _strip_html(self, html_text: str) -> str:
        """Remove HTML tags from text."""
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_text, 'html.parser')
            return soup.get_text(separator='\n', strip=True)
        except ImportError:
            # Basic regex fallback
            import re
            clean = re.sub(r'<[^>]+>', '', html_text)
            return clean.strip()

    def _fetch_article_text(self, url: str) -> str:
        """Fetch and extract text from article URL."""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            r = requests.get(url, headers=headers, timeout=15)

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(r.text, 'html.parser')

            # Remove non-content elements
            for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                tag.decompose()

            article = soup.find('article') or soup.find('main') or soup.find('.post-content')
            if article:
                return article.get_text(separator='\n', strip=True)

            return ''
        except Exception as e:
            print(f"[MediumService] Article fetch failed for {url}: {e}")
            return ''
