"""
Twitter Profile Scraper — Selenium Fallback
Raspa posts, comentários e RTs do perfil X.com sem autenticação
Usado quando a API v2 atinge rate limit
"""

import time
from dataclasses import dataclass
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Reutiliza o SeleniumScraper já existente
from scraper_service import SeleniumScraper


@dataclass
class ScrapedTweet:
    text: str
    tweet_url: str
    author_username: str
    content_type: str  # tweet | reply | retweet
    timestamp: str
    likes: int
    retweets: int


class TwitterProfileScraper:
    """
    Scraper do perfil público X.com.
    Não requer autenticação — apenas perfis públicos.
    """

    def __init__(self, headless: bool = True):
        self.headless = headless

    def _resolve_handle(self, person_name: str, handle: Optional[str]) -> str:
        """Resolve o @handle: usa direto se fornecido, senão tenta heurística"""
        if handle:
            return handle.lstrip('@')
        # Heurística: converte nome para slug (ex: "Elon Musk" → "elonmusk")
        return person_name.lower().replace(' ', '').replace('.', '')

    def scrape_profile(
        self,
        person_name: str,
        twitter_handle: Optional[str] = None,
        max_posts: int = 100,
        include_replies: bool = True,
        include_retweets: bool = True
    ) -> dict:
        """
        Raspa o perfil público do X.com.
        Navega para x.com/@handle e faz scroll progressivo.
        """
        handle = self._resolve_handle(person_name, twitter_handle)
        url = f"https://x.com/{handle}"

        stats = {
            "total_tweets": 0,
            "total_replies": 0,
            "total_retweets": 0,
            "source": "selenium_scraper",
            "profile_url": url,
            "error": None
        }

        tweets: list[ScrapedTweet] = []

        try:
            with SeleniumScraper(headless=self.headless) as scraper:
                scraper.driver.get(url)
                time.sleep(4)  # Aguarda carregamento do perfil

                # Verificar se perfil existe
                if "This account doesn't exist" in scraper.driver.page_source:
                    stats["error"] = f"Perfil @{handle} não existe"
                    return {"stats": stats, "contents": []}

                # Scroll progressivo para coletar posts
                last_height = 0
                collected = set()

                while len(tweets) < max_posts:
                    # Captura tweets visíveis
                    tweet_elements = scraper.driver.find_elements(
                        By.CSS_SELECTOR, 'article[data-testid="tweet"]'
                    )

                    for el in tweet_elements:
                        try:
                            tweet_id = el.get_attribute("aria-labelledby") or ""
                            if tweet_id in collected:
                                continue
                            collected.add(tweet_id)

                            # Texto
                            text_el = el.find_elements(
                                By.CSS_SELECTOR, '[data-testid="tweetText"]'
                            )
                            text = text_el[0].text if text_el else ""
                            if not text:
                                continue

                            # Tipo (reply/retweet/tweet)
                            content_type = "tweet"
                            if el.find_elements(By.XPATH, './/*[contains(text(),"Replying to")]'):
                                content_type = "reply"
                                if not include_replies:
                                    continue
                            retweeted = el.find_elements(
                                By.CSS_SELECTOR, '[data-testid="socialContext"]'
                            )
                            if retweeted and "retweeted" in retweeted[0].text.lower():
                                content_type = "retweet"
                                if not include_retweets:
                                    continue

                            # URL do tweet
                            links = el.find_elements(By.CSS_SELECTOR, 'a[href*="/status/"]')
                            tweet_url = links[0].get_attribute("href") if links else url

                            # Métricas (likes, RTs)
                            likes = 0
                            rts = 0
                            metric_els = el.find_elements(
                                By.CSS_SELECTOR, '[data-testid$="-count"]'
                            )
                            if len(metric_els) >= 3:
                                try:
                                    rts = int(metric_els[1].text.replace(',', '') or 0)
                                    likes = int(metric_els[2].text.replace(',', '') or 0)
                                except Exception:
                                    pass

                            # Timestamp
                            time_el = el.find_elements(By.CSS_SELECTOR, 'time')
                            ts = time_el[0].get_attribute("datetime") if time_el else ""

                            tweets.append(ScrapedTweet(
                                text=text,
                                tweet_url=tweet_url,
                                author_username=handle,
                                content_type=content_type,
                                timestamp=ts,
                                likes=likes,
                                retweets=rts
                            ))

                            if content_type == "tweet":
                                stats["total_tweets"] += 1
                            elif content_type == "reply":
                                stats["total_replies"] += 1
                            elif content_type == "retweet":
                                stats["total_retweets"] += 1

                        except Exception:
                            continue

                    # Scroll
                    new_height = scraper.driver.execute_script(
                        "return document.documentElement.scrollHeight"
                    )
                    if new_height == last_height:
                        break  # Fim da página
                    last_height = new_height
                    scraper.driver.execute_script(
                        "window.scrollTo(0, document.documentElement.scrollHeight);"
                    )
                    time.sleep(2.5)

        except Exception as e:
            stats["error"] = str(e)
            return {"stats": stats, "contents": []}

        # Formatar para ETL (mesmo formato da Opção A)
        contents = []
        for t in tweets:
            contents.append({
                "raw_text": t.text,
                "source_type": t.content_type,
                "source_url": t.tweet_url,
                "title": f"Post de @{t.author_username} ({t.timestamp[:10] if t.timestamp else 'sem data'})",
                "author": person_name,
                "metadata": {
                    "username": t.author_username,
                    "likes": t.likes,
                    "retweets": t.retweets,
                    "content_type": t.content_type,
                    "platform": "twitter",
                    "collected_via": "selenium_scraper_fallback",
                    "profile_url": url
                }
            })

        return {"stats": stats, "contents": contents}


# Singleton
_scraper_svc = None

def get_twitter_scraper_service():
    global _scraper_svc
    if _scraper_svc is None:
        _scraper_svc = TwitterProfileScraper(headless=True)
    return _scraper_svc
