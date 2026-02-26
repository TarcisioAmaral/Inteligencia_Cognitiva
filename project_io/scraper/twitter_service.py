"""
Analista X/Twitter — Coleta de posts, comentários e republicações
Usa Twitter API v2 com Bearer Token
"""
import os
import requests
from dataclasses import dataclass, asdict
from typing import Optional
from datetime import datetime

BEARER_TOKEN = os.getenv('TWITTER_BEARER_TOKEN')
BASE_URL = "https://api.twitter.com/2"

HEADERS = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "Content-Type": "application/json"
}

TWEET_FIELDS = "created_at,author_id,public_metrics,entities,referenced_tweets"
USER_FIELDS  = "name,username,description,public_metrics,created_at"
EXPANSIONS   = "author_id,referenced_tweets.id,referenced_tweets.id.author_id"


@dataclass
class TwitterContent:
    tweet_id: str
    text: str
    author_username: str
    author_name: str
    created_at: str
    content_type: str  # 'tweet' | 'reply' | 'retweet' | 'quote'
    likes: int
    retweets: int
    replies: int
    url: str
    referenced_text: Optional[str]  # para quotes/retweets


class TwitterService:
    """Analista Twitter — coleta posts de uma pessoa"""

    # ───────────────────────────────────────────
    # BUSCA DE USUÁRIO
    # ───────────────────────────────────────────
    def get_user_by_name(self, username: str) -> Optional[dict]:
        """Busca usuário pelo @username ou nome"""
        r = requests.get(
            f"{BASE_URL}/users/by/username/{username.lstrip('@')}",
            headers=HEADERS,
            params={"user.fields": USER_FIELDS}
        )
        if r.status_code != 200:
            return None
        return r.json().get("data")

    def search_user_by_name(self, person_name: str) -> Optional[dict]:
        """Busca usuário por nome real (usa search recente como proxy)"""
        # Query filtra por mentions do nome para encontrar o @ correto
        r = requests.get(
            f"{BASE_URL}/tweets/search/recent",
            headers=HEADERS,
            params={
                "query": f'"{person_name}" -is:retweet',
                "max_results": 10,
                "expansions": "author_id",
                "user.fields": USER_FIELDS,
            }
        )
        if r.status_code != 200:
            return None
        data = r.json()
        users = data.get("includes", {}).get("users", [])
        # Retorna o usuário com maior public_metrics.followers_count
        if users:
            return max(users, key=lambda u: u.get("public_metrics", {}).get("followers_count", 0))
        return None

    # ───────────────────────────────────────────
    # COLETA DE TWEETS
    # ───────────────────────────────────────────
    def get_user_tweets(
        self,
        user_id: str,
        max_results: int = 100,
        include_replies: bool = True,
        include_retweets: bool = True
    ) -> list[TwitterContent]:
        """Coleta tweets, comentários e republicações de um usuário"""
        params = {
            "max_results": min(max_results, 100),
            "tweet.fields": TWEET_FIELDS,
            "expansions": EXPANSIONS,
            "user.fields": USER_FIELDS,
        }
        if not include_replies:
            params["exclude"] = "replies"
        if not include_retweets:
            params["exclude"] = params.get("exclude", "") + ",retweets"

        r = requests.get(
            f"{BASE_URL}/users/{user_id}/tweets",
            headers=HEADERS,
            params=params
        )

        if r.status_code == 429:
            raise Exception("RATE_LIMIT_EXCEEDED")
        if r.status_code != 200:
            raise Exception(f"Twitter API error: {r.status_code} — {r.text}")

        data = r.json()
        tweets = data.get("data", [])
        includes = data.get("includes", {})
        users_map = {u["id"]: u for u in includes.get("users", [])}
        tweets_map = {t["id"]: t for t in includes.get("tweets", [])}

        results = []
        for tweet in tweets:
            author = users_map.get(tweet.get("author_id"), {})
            metrics = tweet.get("public_metrics", {})

            # Classificar tipo
            content_type = "tweet"
            referenced_text = None
            for ref in tweet.get("referenced_tweets", []):
                if ref["type"] == "retweeted":
                    content_type = "retweet"
                    referenced_text = tweets_map.get(ref["id"], {}).get("text")
                elif ref["type"] == "replied_to":
                    content_type = "reply"
                elif ref["type"] == "quoted":
                    content_type = "quote"
                    referenced_text = tweets_map.get(ref["id"], {}).get("text")

            results.append(TwitterContent(
                tweet_id=tweet["id"],
                text=tweet["text"],
                author_username=author.get("username", ""),
                author_name=author.get("name", ""),
                created_at=tweet.get("created_at", ""),
                content_type=content_type,
                likes=metrics.get("like_count", 0),
                retweets=metrics.get("retweet_count", 0),
                replies=metrics.get("reply_count", 0),
                url=f"https://x.com/{author.get('username', '')}/status/{tweet['id']}",
                referenced_text=referenced_text
            ))

        return results

    # ───────────────────────────────────────────
    # BUSCA FULL-TEXT
    # ───────────────────────────────────────────
    def search_person_tweets(self, person_name: str, max_results: int = 50) -> list[dict]:
        """Busca tweets recentes sobre uma pessoa (não por perfil)"""
        r = requests.get(
            f"{BASE_URL}/tweets/search/recent",
            headers=HEADERS,
            params={
                "query": f'(from:{person_name}) OR "{person_name}" -is:retweet lang:pt',
                "max_results": min(max_results, 100),
                "tweet.fields": TWEET_FIELDS,
                "expansions": "author_id",
                "user.fields": USER_FIELDS,
            }
        )
        if r.status_code == 429:
            raise Exception("RATE_LIMIT_EXCEEDED")
        return r.json().get("data", [])

    # ───────────────────────────────────────────
    # PIPELINE COMPLETO
    # ───────────────────────────────────────────
    def collect_person_twitter(
        self,
        person_name: str,
        twitter_handle: Optional[str] = None,
        max_posts: int = 100,
        include_replies: bool = True,
        include_retweets: bool = True
    ) -> dict:
        """
        Pipeline completo de coleta do Twitter para uma pessoa.
        1. Encontra o usuário (@handle ou busca por nome)
        2. Coleta tweets, replies, RTs
        3. Retorna formatado para ETL
        """
        stats = {
            "total_tweets": 0,
            "total_replies": 0,
            "total_retweets": 0,
            "total_quotes": 0,
            "user_found": False,
            "error": None
        }

        try:
            # 1. Encontrar usuário
            user = None
            if twitter_handle:
                user = self.get_user_by_name(twitter_handle)
            if not user:
                user = self.search_user_by_name(person_name)

            if not user:
                stats["error"] = "Usuário não encontrado no Twitter"
                return {"stats": stats, "contents": []}

            stats["user_found"] = True
            user_id = user["id"]

            # 2. Coletar tweets
            tweets = self.get_user_tweets(
                user_id,
                max_results=max_posts,
                include_replies=include_replies,
                include_retweets=include_retweets
            )

            # 3. Contar por tipo
            for t in tweets:
                if t.content_type == "tweet":
                    stats["total_tweets"] += 1
                elif t.content_type == "reply":
                    stats["total_replies"] += 1
                elif t.content_type == "retweet":
                    stats["total_retweets"] += 1
                elif t.content_type == "quote":
                    stats["total_quotes"] += 1

            # 4. Formatar para ETL
            contents = []
            for t in tweets:
                # Ignorar retweets puros (pouco valor cognitivo)
                if t.content_type == "retweet" and not include_retweets:
                    continue

                text = t.text
                if t.referenced_text:
                    text = f"[{t.content_type.upper()}]: {t.text}\n\nREFERENCIA: {t.referenced_text}"

                contents.append({
                    "raw_text": text,
                    "source_type": t.content_type,  # tweet | reply | quote
                    "source_url": t.url,
                    "title": f"Tweet de @{t.author_username} — {t.created_at[:10]}",
                    "author": t.author_name,
                    "metadata": {
                        "tweet_id": t.tweet_id,
                        "username": t.author_username,
                        "likes": t.likes,
                        "retweets": t.retweets,
                        "replies": t.replies,
                        "content_type": t.content_type,
                        "platform": "twitter",
                        "collected_via": "twitter_api_v2"
                    }
                })

            return {
                "user": {"id": user_id, "username": user.get("username"), "name": user.get("name")},
                "stats": stats,
                "contents": contents
            }

        except Exception as e:
            if "RATE_LIMIT_EXCEEDED" in str(e):
                stats["error"] = "RATE_LIMIT_EXCEEDED"
            else:
                stats["error"] = str(e)
            return {"stats": stats, "contents": []}


# Singleton
_twitter_service = None

def get_twitter_service():
    global _twitter_service
    if _twitter_service is None:
        _twitter_service = TwitterService()
    return _twitter_service
