"""
News Service — Extração de Artigos de Notícia
Usa Selenium Scraper para encontrar notícias e newspaper3k para extração.
"""

import os
import requests
from typing import List, Dict, Optional

class NewsService:
    def __init__(self):
        self._newspaper_available = None

    def _check_newspaper(self) -> bool:
        """Check if newspaper3k is available."""
        if self._newspaper_available is None:
            try:
                import newspaper
                self._newspaper_available = True
            except ImportError:
                print("[NewsService] newspaper3k not installed. Run: pip install newspaper3k")
                self._newspaper_available = False
        return self._newspaper_available

    def collect_news(self, person_name: str, person_id: str = None, max_results: int = 10) -> List[Dict]:
        """
        Collect news articles about a person using Selenium Scraper.
        """
        articles = []
        
        print(f"[NewsService] Searching news via Selenium for: {person_name}")
        from scraper_service import search_person_content
        
        try:
            # Uses Selenium to search Google/DuckDuckGo via browser automation
            results = search_person_content(person_name, max_results=max_results)
            
            for res in results:
                # Filter for articles (ignore videos/podcasts for this service)
                if res['content_type'] == 'article':
                     articles.append({
                        'person_id': person_id,
                        'source_type': 'news',
                        'source_url': res['url'],
                        'title': res['title'],
                        'author': person_name, 
                        'raw_text': res['content'],
                        'metadata': {
                            'source': res['source'],
                            'collected_via': 'selenium_scraper'
                        }
                    })
            
            print(f"[NewsService] Found {len(articles)} articles via Selenium.")
            
        except Exception as e:
             print(f"[NewsService] Selenium search failed: {e}")

        return articles

    # The following methods are kept but unused, or can be removed if strictly cleaning up.
    # For now, I'll remove the unused Exa/Google specific methods to keep it clean.

