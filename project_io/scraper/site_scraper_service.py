"""
Site Scraper Service — Generic Website/Blog Scraper
Uses requests + BeautifulSoup to extract text from personal sites and blogs.
"""

import requests
from urllib.parse import urljoin, urlparse


class SiteScraperService:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

    def scrape_site(self, url: str, person_id: str = None, max_pages: int = 10) -> list[dict]:
        """
        Scrape a personal website or blog.

        Args:
            url: Base URL of the site
            person_id: Person ID for tracking
            max_pages: Maximum number of pages to scrape
        """
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            return [{
                'error': 'beautifulsoup4 not installed. Run: pip install beautifulsoup4',
                'source_type': 'blog'
            }]

        pages = []
        visited = set()
        to_visit = [url]
        base_domain = urlparse(url).netloc

        while to_visit and len(visited) < max_pages:
            current_url = to_visit.pop(0)

            if current_url in visited:
                continue

            visited.add(current_url)

            try:
                r = requests.get(current_url, headers=self.headers, timeout=15)
                if r.status_code != 200:
                    continue

                soup = BeautifulSoup(r.text, 'html.parser')

                # Extract page content
                page_data = self._extract_page(soup, current_url, person_id)
                if page_data and page_data.get('raw_text') and len(page_data['raw_text']) > 100:
                    pages.append(page_data)

                # Find more links on same domain
                if len(visited) < max_pages:
                    for link in soup.find_all('a', href=True):
                        href = link['href']
                        full_url = urljoin(current_url, href)

                        # Only follow links on same domain
                        if urlparse(full_url).netloc == base_domain and full_url not in visited:
                            # Skip non-content URLs
                            skip_patterns = ['#', 'javascript:', 'mailto:', '.pdf', '.jpg', '.png', '.gif', '.css', '.js']
                            if not any(pattern in full_url.lower() for pattern in skip_patterns):
                                to_visit.append(full_url)

            except Exception as e:
                print(f"[SiteScraperService] Failed to scrape {current_url}: {e}")
                continue

        return pages

    def scrape_single_page(self, url: str, person_id: str = None) -> dict | None:
        """Scrape a single page and extract content."""
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            return None

        try:
            r = requests.get(url, headers=self.headers, timeout=15)
            soup = BeautifulSoup(r.text, 'html.parser')
            return self._extract_page(soup, url, person_id)
        except Exception as e:
            print(f"[SiteScraperService] Failed to scrape {url}: {e}")
            return None

    def _extract_page(self, soup, url: str, person_id: str = None) -> dict | None:
        """Extract meaningful content from a BeautifulSoup parsed page."""
        # Remove non-content elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'form']):
            tag.decompose()

        # Get title
        title = ''
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text().strip()

        h1 = soup.find('h1')
        if h1:
            title = h1.get_text().strip() or title

        # Get main content
        article = soup.find('article') or soup.find('main') or soup.find('.content') or soup.find('#content')
        if article:
            text = article.get_text(separator='\n', strip=True)
        else:
            body = soup.find('body')
            text = body.get_text(separator='\n', strip=True) if body else ''

        if not text or len(text) < 100:
            return None

        # Get meta description
        meta_desc = ''
        meta_tag = soup.find('meta', attrs={'name': 'description'})
        if meta_tag:
            meta_desc = meta_tag.get('content', '')

        return {
            'person_id': person_id,
            'source_type': 'blog',
            'source_url': url,
            'title': title or 'Untitled Page',
            'author': '',
            'raw_text': text,
            'metadata': {
                'title': title,
                'meta_description': meta_desc,
                'domain': urlparse(url).netloc,
                'collected_via': 'site_scraper'
            }
        }
