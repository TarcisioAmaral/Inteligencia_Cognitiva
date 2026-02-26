"""
Selenium-based Web Scraper for PROJECT_IO
Coleta dados brutos de múltiplas fontes sobre uma pessoa
"""

import os
import time
import re
import json
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from urllib.parse import quote_plus

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup


@dataclass
class ScrapedContent:
    """Represents scraped content from a source"""
    title: str
    url: str
    content: str
    source: str
    content_type: str  # 'article', 'interview', 'podcast', 'tweet', 'video'
    metadata: Dict


class SeleniumScraper:
    """
    Selenium-based web scraper for collecting raw data about a person.
    Searches multiple sources and extracts full text content.
    Supports BraveSearch API, DuckDuckGo HTML, and Google Selenium as search backends.
    """

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None
        self._brave_api_key = os.getenv('BRAVE_SEARCH_API_KEY', '')
        self._init_driver()

    def _init_driver(self):
        """Initialize Chrome WebDriver with options"""
        options = Options()
        
        if self.headless:
            options.add_argument('--headless=new')
        
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)

        try:
            # Use Selenium's built-in driver management (Selenium 4.6+)
            # This automatically downloads and manages the correct driver
            self.driver = webdriver.Chrome(options=options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        except Exception as e:
            print(f"Error initializing Chrome driver: {e}")
            # Fallback: try with webdriver_manager
            try:
                print("Trying with webdriver_manager...")
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=options)
            except Exception as e2:
                print(f"Fallback also failed: {e2}")
                raise

    def search_person(self, person_name: str, max_results: int = 10, include_youtube: bool = True) -> List[ScrapedContent]:
        """
        Search for information about a person across multiple sources.
        Uses cascade: BraveSearch API → DuckDuckGo → Google Selenium.
        
        Args:
            person_name: Name of the person to search
            max_results: Maximum number of results per source
            include_youtube: Whether to also run a selenium search on YouTube
            
        Returns:
            List of ScrapedContent objects
        """
        all_content = []
        
        # Search queries for comprehensive coverage
        queries = [
            f'"{person_name}" interview',
            f'"{person_name}" podcast transcript',
            f'"{person_name}" philosophy ideas',
            f'"{person_name}" speech full text',
        ]

        # ── Try BraveSearch API first (no bot detection, high quality) ──
        if self._brave_api_key:
            print(f"[SEARCH] Using BraveSearch API for: {person_name}")
            brave_results = self._search_brave(person_name, queries, max_results)
            if brave_results:
                all_content.extend(brave_results)
                print(f"[SEARCH] BraveSearch returned {len(brave_results)} results")
            else:
                print("[SEARCH] BraveSearch returned 0 results, falling back...")
        
        # ── Fallback to DuckDuckGo HTML (less bot detection than Google) ──
        if len(all_content) < max_results:
            remaining = max_results - len(all_content)
            print(f"[SEARCH] Using DuckDuckGo for: {person_name} (need {remaining} more results)")
            ddg_results = self._search_duckduckgo(person_name, queries, remaining)
            if ddg_results:
                all_content.extend(ddg_results)
                print(f"[SEARCH] DuckDuckGo returned {len(ddg_results)} results")
            else:
                print("[SEARCH] DuckDuckGo returned 0 results, falling back to Google...")
        
        # ── Last resort: Google via Selenium (may get CAPTCHA) ──
        if len(all_content) < max_results:
            remaining = max_results - len(all_content)
            print(f"[SEARCH] Using Google Selenium for: {person_name} (need {remaining} more results)")
            google_results = self._search_google(person_name, queries, remaining)
            all_content.extend(google_results)

        # Search YouTube (for video metadata)
        if include_youtube:
            print(f"[SEARCH] Searching YouTube for: {person_name}")
            youtube_results = self._search_youtube(person_name, max_results // 2)
            all_content.extend(youtube_results)

        return all_content

    def _search_brave(self, person_name: str, queries: List[str], max_results: int) -> List[ScrapedContent]:
        """Search using Brave Search API (free tier: 2000 queries/month)"""
        import requests as req
        results = []
        seen_urls = set()
        
        for query in queries:
            try:
                response = req.get(
                    'https://api.search.brave.com/res/v1/web/search',
                    headers={
                        'Accept': 'application/json',
                        'Accept-Encoding': 'gzip',
                        'X-Subscription-Token': self._brave_api_key
                    },
                    params={
                        'q': query,
                        'count': min(max_results, 10)
                    },
                    timeout=10
                )
                
                if response.status_code != 200:
                    print(f"  [BRAVE] API error {response.status_code}: {response.text[:100]}")
                    continue
                
                data = response.json()
                web_results = data.get('web', {}).get('results', [])
                
                for item in web_results:
                    url = item.get('url', '')
                    if url in seen_urls:
                        continue
                    
                    # Skip social media (we have dedicated services for those)
                    skip_domains = ['youtube.com', 'facebook.com', 'twitter.com', 'instagram.com', 'linkedin.com']
                    if any(domain in url for domain in skip_domains):
                        continue
                    
                    seen_urls.add(url)
                    title = item.get('title', 'No title')
                    description = item.get('description', '')
                    
                    # Scrape actual page content
                    content = self._scrape_page_content(url)
                    
                    if content and len(content) > 200:
                        results.append(ScrapedContent(
                            title=title,
                            url=url,
                            content=content,
                            source=self._extract_domain(url),
                            content_type=self._detect_content_type(url, title),
                            metadata={'person_name': person_name, 'query': query, 'search_engine': 'brave'}
                        ))
                        print(f"  [BRAVE] Scraped: {title[:50]}...")
                    
            except Exception as e:
                print(f"  [BRAVE] Error searching for '{query}': {e}")
                continue
        
        return results

    def _search_duckduckgo(self, person_name: str, queries: List[str], max_results: int) -> List[ScrapedContent]:
        """Search DuckDuckGo via HTML scraping (less bot detection than Google)"""
        results = []
        seen_urls = set()
        
        for query in queries:
            try:
                search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
                self.driver.get(search_url)
                time.sleep(2)
                
                # DuckDuckGo HTML version has simple structure
                links = self.driver.find_elements(By.CSS_SELECTOR, 'a.result__a')
                
                for link in links[:max_results]:
                    try:
                        url = link.get_attribute('href')
                        title = link.text
                        
                        if not url or url in seen_urls:
                            continue
                        
                        # DuckDuckGo wraps URLs in a redirect — extract the real URL
                        if 'duckduckgo.com' in url:
                            from urllib.parse import parse_qs, urlparse
                            parsed = urlparse(url)
                            params = parse_qs(parsed.query)
                            url = params.get('uddg', [url])[0]
                        
                        # Skip social media
                        skip_domains = ['youtube.com', 'facebook.com', 'twitter.com', 'instagram.com', 'linkedin.com']
                        if any(domain in url for domain in skip_domains):
                            continue
                        
                        seen_urls.add(url)
                        
                        # Scrape actual page content
                        content = self._scrape_page_content(url)
                        
                        if content and len(content) > 200:
                            results.append(ScrapedContent(
                                title=title,
                                url=url,
                                content=content,
                                source=self._extract_domain(url),
                                content_type=self._detect_content_type(url, title),
                                metadata={'person_name': person_name, 'query': query, 'search_engine': 'duckduckgo'}
                            ))
                            print(f"  [DDG] Scraped: {title[:50]}...")
                            
                    except Exception as e:
                        continue
                        
            except Exception as e:
                print(f"  [DDG] Error searching for '{query}': {e}")
                continue
        
        return results

    def _search_google(self, person_name: str, queries: List[str], max_results: int) -> List[ScrapedContent]:
        """Search Google and extract content from results"""
        results = []
        seen_urls = set()

        for query in queries:
            try:
                search_url = f"https://www.google.com/search?q={quote_plus(query)}&num={max_results}"
                self.driver.get(search_url)
                time.sleep(2)  # Wait for page load

                # Find all search result links
                search_results = self.driver.find_elements(By.CSS_SELECTOR, 'div.g a[href^="http"]')
                
                for i, result in enumerate(search_results[:max_results]):
                    try:
                        url = result.get_attribute('href')
                        
                        if not url or url in seen_urls:
                            continue
                        
                        # Skip certain domains
                        skip_domains = ['youtube.com', 'facebook.com', 'twitter.com', 'instagram.com', 'linkedin.com']
                        if any(domain in url for domain in skip_domains):
                            continue
                        
                        seen_urls.add(url)
                        
                        # Get title
                        title_element = result.find_element(By.CSS_SELECTOR, 'h3')
                        title = title_element.text if title_element else "No title"
                        
                        # Scrape the actual page content
                        content = self._scrape_page_content(url)
                        
                        if content and len(content) > 200:  # Only include substantial content
                            results.append(ScrapedContent(
                                title=title,
                                url=url,
                                content=content,
                                source=self._extract_domain(url),
                                content_type=self._detect_content_type(url, title),
                                metadata={'person_name': person_name, 'query': query}
                            ))
                            print(f"  Scraped: {title[:50]}...")
                            
                    except Exception as e:
                        print(f"  Error scraping result: {e}")
                        continue
                        
            except Exception as e:
                print(f"Error searching Google for '{query}': {e}")
                continue

        return results

    def _search_youtube(self, person_name: str, max_results: int) -> List[ScrapedContent]:
        """Search YouTube for videos about the person"""
        results = []
        
        try:
            search_url = f"https://www.youtube.com/results?search_query={quote_plus(person_name + ' interview')}"
            self.driver.get(search_url)
            time.sleep(3)

            # Wait for video results
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'ytd-video-renderer'))
            )

            videos = self.driver.find_elements(By.CSS_SELECTOR, 'ytd-video-renderer')[:max_results]

            for video in videos:
                try:
                    title_element = video.find_element(By.CSS_SELECTOR, '#video-title')
                    title = title_element.text
                    video_url = title_element.get_attribute('href')
                    
                    # Get description snippet
                    try:
                        description = video.find_element(By.CSS_SELECTOR, '#description-inline-expander').text
                    except:
                        description = ""

                    # Get video metadata
                    try:
                        metadata_text = video.find_element(By.CSS_SELECTOR, '#metadata-line').text
                    except:
                        metadata_text = ""

                    results.append(ScrapedContent(
                        title=title,
                        url=video_url,
                        content=f"{title}\n\n{description}\n\n{metadata_text}",
                        source='youtube.com',
                        content_type='video',
                        metadata={'person_name': person_name}
                    ))
                    
                except Exception as e:
                    continue

        except Exception as e:
            print(f"Error searching YouTube: {e}")

        return results

    def _scrape_page_content(self, url: str) -> str:
        """Scrape full text content from a URL"""
        try:
            self.driver.get(url)
            time.sleep(2)

            # Try to find main content area
            content_selectors = [
                'article',
                '[class*="content"]',
                '[class*="article"]',
                '[class*="post"]',
                '[class*="body"]',
                'main',
                '.entry-content',
                '.post-content',
                '.article-content',
            ]

            content = ""
            for selector in content_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for element in elements:
                        text = element.text.strip()
                        if len(text) > len(content):
                            content = text
                except:
                    continue

            # Fallback to body
            if not content:
                try:
                    body = self.driver.find_element(By.TAG_NAME, 'body')
                    content = body.text.strip()
                except:
                    pass

            # Clean up content
            content = self._clean_content(content)
            
            return content

        except Exception as e:
            print(f"Error scraping {url}: {e}")
            return ""

    def _clean_content(self, content: str) -> str:
        """Clean and normalize scraped content"""
        # Remove excessive whitespace
        content = re.sub(r'\n{3,}', '\n\n', content)
        content = re.sub(r' {2,}', ' ', content)
        
        # Remove common noise
        noise_patterns = [
            r'Subscribe.*?\n',
            r'Follow us.*?\n',
            r'Share this.*?\n',
            r'Copyright \d{4}.*?\n',
            r'All rights reserved.*?\n',
            r'Cookie Policy.*?\n',
            r'Privacy Policy.*?\n',
        ]
        
        for pattern in noise_patterns:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)

        return content.strip()

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc.replace('www.', '')
        except:
            return 'unknown'

    def _detect_content_type(self, url: str, title: str) -> str:
        """Detect the type of content based on URL and title"""
        url_lower = url.lower()
        title_lower = title.lower()

        if 'youtube' in url_lower or 'video' in url_lower:
            return 'video'
        elif 'podcast' in url_lower or 'podcast' in title_lower:
            return 'podcast'
        elif 'interview' in title_lower:
            return 'interview'
        elif 'tweet' in url_lower or 'twitter' in url_lower:
            return 'tweet'
        elif 'blog' in url_lower or 'medium' in url_lower:
            return 'article'
        else:
            return 'article'

    def close(self):
        """Close the browser driver"""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def search_person_content(person_name: str, max_results: int = 10, headless: bool = True, include_youtube: bool = True) -> List[Dict]:
    """
    Convenience function to search for content about a person.
    
    Args:
        person_name: Name of the person to search
        max_results: Maximum results per source
        headless: Run browser in headless mode
        include_youtube: Whether to run selenium search on YouTube
        
    Returns:
        List of content dictionaries
    """
    with SeleniumScraper(headless=headless) as scraper:
        results = scraper.search_person(person_name, max_results, include_youtube=include_youtube)
        return [asdict(r) for r in results]


if __name__ == '__main__':
    # Test the scraper
    import sys
    
    person = sys.argv[1] if len(sys.argv) > 1 else "Elon Musk"
    print(f"Searching for: {person}")
    
    results = search_person_content(person, max_results=5)
    
    print(f"\nFound {len(results)} results:")
    for i, r in enumerate(results, 1):
        print(f"\n{i}. {r['title']}")
        print(f"   Source: {r['source']}")
        print(f"   Type: {r['content_type']}")
        print(f"   URL: {r['url']}")
        print(f"   Content length: {len(r['content'])} chars")
