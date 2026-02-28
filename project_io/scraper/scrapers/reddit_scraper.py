"""
Reddit Scraper — DeepSearch V2
PRAW (API oficial gratuita) com fallback para Crawl4AI + DDG
"""

import os
from typing import List, Dict, Optional


REDDIT_CLIENT_ID     = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT    = os.getenv("REDDIT_USER_AGENT", "DeepSearch/2.0")
MAX_POSTS            = int(os.getenv("REDDIT_MAX_POSTS", "50"))


class RedditScraper:
    """
    Reddit scraper via PRAW (API oficial).
    Fallback: Crawl4AI scraping + DDG site:reddit.com
    """

    def collect(
        self,
        person_name: str,
        max_posts: int = None,
        subreddits: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Collect Reddit posts mentioning a person.
        """
        max_posts = max_posts or MAX_POSTS

        # Try PRAW first
        if REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET:
            try:
                results = self._collect_praw(person_name, max_posts, subreddits)
                if results:
                    return results
            except Exception as e:
                print(f"[Reddit] PRAW error: {e}")

        # Fallback: DDG site:reddit.com
        print("[Reddit] PRAW failed/unconfigured, using DDG fallback")
        return self._collect_ddg(person_name, max_posts)

    def _collect_praw(
        self,
        person_name: str,
        max_posts: int,
        subreddits: Optional[List[str]],
    ) -> List[Dict]:
        """Collect via PRAW official API."""
        import praw

        reddit = praw.Reddit(
            client_id=REDDIT_CLIENT_ID,
            client_secret=REDDIT_CLIENT_SECRET,
            user_agent=REDDIT_USER_AGENT,
        )

        results = []
        seen_ids = set()
        subreddit_target = "+".join(subreddits) if subreddits else "all"

        for submission in reddit.subreddit(subreddit_target).search(
            f'"{person_name}"',
            limit=max_posts,
            sort="relevance",
            time_filter="all",
        ):
            if submission.id in seen_ids:
                continue
            seen_ids.add(submission.id)

            # Combine title + selftext
            content = submission.title
            if submission.selftext and len(submission.selftext) > 50:
                content = f"{submission.title}\n\n{submission.selftext}"

            # Top comments (up to 5)
            top_comments = []
            try:
                submission.comments.replace_more(limit=0)
                for comment in submission.comments[:5]:
                    if hasattr(comment, "body") and len(comment.body or "") > 50:
                        top_comments.append(comment.body)
            except Exception:
                pass

            if top_comments:
                content += "\n\n--- Top Comments ---\n" + "\n\n".join(top_comments)

            results.append({
                "title": submission.title,
                "url": f"https://reddit.com{submission.permalink}",
                "content": content,
                "source": "reddit.com",
                "content_type": "reddit_post",
                "metadata": {
                    "subreddit": submission.subreddit.display_name,
                    "score": submission.score,
                    "num_comments": submission.num_comments,
                    "created_utc": submission.created_utc,
                    "person_name": person_name,
                    "platform": "reddit",
                    "collected_via": "praw",
                },
                "quality_score": 0,
            })

        return results

    def _collect_ddg(self, person_name: str, max_posts: int) -> List[Dict]:
        """Fallback: DDG site:reddit.com search."""
        try:
            from search.duckduckgo_search import get_ddg_search

            ddg = get_ddg_search()
            query = f'"{person_name}" site:reddit.com'
            raw = ddg.search(query, max_results=max_posts)

            results = []
            for r in raw:
                url = r.get("url", "")
                if "reddit.com" not in url:
                    continue
                results.append({
                    "title": r.get("title", "Reddit Post"),
                    "url": url,
                    "content": r.get("body", ""),
                    "source": "reddit.com",
                    "content_type": "reddit_post",
                    "metadata": {
                        "person_name": person_name,
                        "platform": "reddit",
                        "collected_via": "duckduckgo_fallback",
                    },
                    "quality_score": 0,
                })
            return results

        except Exception as e:
            print(f"[Reddit] DDG fallback error: {e}")
            return []
