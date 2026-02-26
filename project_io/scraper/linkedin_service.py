"""
LinkedIn Service — Playwright com Login
LinkedIn não tem API pública. Solução: Playwright headless com conta própria,
com delays humanos para evitar bloqueio.

⚠️ BETA: LinkedIn pode bloquear scraping. Use com moderação.
"""

import os
import random
import time


class LinkedInService:
    def collect_profile(self, linkedin_url: str, person_id: str) -> dict:
        """
        Collect LinkedIn profile data (About + recent posts).
        Requires: playwright, LINKEDIN_EMAIL, LINKEDIN_PASSWORD env vars.
        """
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return {
                'error': 'playwright not installed. Run: pip install playwright && playwright install chromium',
                'person_id': person_id,
                'source_type': 'linkedin'
            }

        email = os.getenv('LINKEDIN_EMAIL')
        password = os.getenv('LINKEDIN_PASSWORD')

        if not email or not password:
            return {
                'error': 'LINKEDIN_EMAIL and LINKEDIN_PASSWORD must be set in .env',
                'person_id': person_id,
                'source_type': 'linkedin'
            }

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                ctx = browser.new_context(
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                )
                page = ctx.new_page()

                # Login
                page.goto('https://www.linkedin.com/login')
                page.fill('#username', email)
                page.fill('#password', password)
                time.sleep(random.uniform(1, 3))  # delay humano
                page.click('[type=submit]')
                page.wait_for_load_state('networkidle')

                # Navega para o perfil
                page.goto(linkedin_url)
                time.sleep(random.uniform(2, 5))

                # Extrai dados prioritários
                about = ''
                try:
                    about_el = page.query_selector('.pv-shared-text-with-see-more')
                    if about_el:
                        about = about_el.text_content() or ''
                except Exception:
                    pass

                posts_text = self._collect_posts(page)

                browser.close()

                return {
                    'person_id': person_id,
                    'source_type': 'linkedin',
                    'source_url': linkedin_url,
                    'title': f'LinkedIn Profile',
                    'author': '',
                    'raw_text': f'ABOUT:\n{about}\n\nPOSTS:\n{posts_text}',
                    'metadata': {
                        'type': 'profile',
                        'has_about': bool(about),
                        'collected_via': 'playwright'
                    }
                }
        except Exception as e:
            return {
                'error': f'LinkedIn scraping failed: {str(e)}',
                'person_id': person_id,
                'source_type': 'linkedin'
            }

    def _collect_posts(self, page) -> str:
        """Scroll and collect recent posts from profile."""
        try:
            # Scroll para carregar posts
            for _ in range(3):
                page.evaluate('window.scrollBy(0, 1000)')
                time.sleep(random.uniform(1, 2))

            posts = page.query_selector_all('.feed-shared-update-v2')
            texts = []
            for post in posts[:20]:  # máx 20 posts
                t = post.text_content()
                if t:
                    texts.append(t.strip())

            return '\n---\n'.join(texts)
        except Exception as e:
            print(f"[LinkedInService] Post collection failed: {e}")
            return ''
