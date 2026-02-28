"""
Instagram Scraper V2 — DeepSearch V2
Baseado em instagram_investigator_cli.md
API privada i.instagram.com/api/v1 — requer apenas sessionid cookie
Sem instaloader, sem selenium.
"""

import os
import time
from typing import List, Dict, Optional
from urllib.parse import quote_plus


MAX_PROFILES = int(os.getenv("INSTAGRAM_MAX_POSTS", "50"))

HEADERS_PROFILE = {
    "User-Agent": "iphone_ua",
    "x-ig-app-id": "936619743392459",
}
HEADERS_INFO = {
    "User-Agent": "Instagram 64.0.0.14.96",
}
HEADERS_LOOKUP = {
    "Accept-Language": "en-US",
    "User-Agent": "Instagram 101.0.0.15.120",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "X-IG-App-ID": "124024574287414",
    "Accept-Encoding": "gzip, deflate",
    "Host": "i.instagram.com",
    "Connection": "keep-alive",
}


class InstagramScraperV2:
    """
    Instagram scraper usando API privada (i.instagram.com/api/v1).
    Requer sessionid cookie do usuário.
    Fallback: DDG site:instagram.com
    """

    def __init__(self, cookie_session_manager=None):
        self._csm = cookie_session_manager

    def collect(
        self,
        person_name: str,
        instagram_handle: Optional[str] = None,
    ) -> List[Dict]:
        """
        Collect Instagram profile data for a person.
        """
        session_id = self._get_session_id()

        if not session_id:
            print("[Instagram] No sessionid — using DDG fallback")
            return self._collect_ddg(person_name, instagram_handle)

        handle = instagram_handle
        if not handle:
            # Try to discover handle via DDG
            handle = self._discover_handle(person_name)

        if not handle:
            print(f"[Instagram] Could not find Instagram handle for {person_name}")
            return self._collect_ddg(person_name, None)

        handle = handle.lstrip("@")

        try:
            # Step 1: Get user_id
            user_id_data = self._get_user_id(handle, session_id)
            if user_id_data.get("error"):
                print(f"[Instagram] get_user_id error: {user_id_data['error']}")
                return self._collect_ddg(person_name, handle)

            user_id = user_id_data["id"]
            time.sleep(1)

            # Step 2: Get full profile info
            info_data = self._get_user_info(user_id, session_id)
            if info_data.get("error"):
                print(f"[Instagram] get_user_info error: {info_data['error']}")
                return self._collect_ddg(person_name, handle)

            user_info = info_data["user"]
            time.sleep(1)

            # Step 3: Advanced lookup (obfuscated email/phone)
            advanced_data = self._advanced_lookup(handle)
            advanced = advanced_data.get("user", {}) if not advanced_data.get("error") else {}

            # Merge all data
            combined = {**user_info, **advanced}
            return [self._format_profile(combined, person_name, handle)]

        except Exception as e:
            print(f"[Instagram] Error: {e}")
            return self._collect_ddg(person_name, handle)

    # ─── API calls (from instagram_investigator_cli.md) ──────────────────────

    def _get_user_id(self, username: str, session_id: str) -> Dict:
        """GET /api/v1/users/web_profile_info/?username={username}"""
        try:
            import requests
            url = f"https://i.instagram.com/api/v1/users/web_profile_info/?username={username}"
            resp = requests.get(url, headers=HEADERS_PROFILE, cookies={"sessionid": session_id}, timeout=30)

            if resp.status_code == 404:
                return {"id": None, "error": "User not found"}
            if resp.status_code == 429:
                return {"id": None, "error": "Rate limit reached"}

            data = resp.json()
            user_id = data["data"]["user"]["id"]
            return {"id": user_id, "error": None}

        except Exception as e:
            return {"id": None, "error": str(e)}

    def _get_user_info(self, user_id: str, session_id: str) -> Dict:
        """GET /api/v1/users/{user_id}/info/"""
        try:
            import requests
            url = f"https://i.instagram.com/api/v1/users/{user_id}/info/"
            resp = requests.get(url, headers=HEADERS_INFO, cookies={"sessionid": session_id}, timeout=30)

            if resp.status_code == 429:
                return {"user": None, "error": "Rate limit reached"}

            resp.raise_for_status()
            data = resp.json()
            user_info = data.get("user")
            if not user_info:
                return {"user": None, "error": "User not found"}

            user_info["userID"] = user_id
            return {"user": user_info, "error": None}

        except Exception as e:
            return {"user": None, "error": str(e)}

    def _advanced_lookup(self, username: str) -> Dict:
        """POST /api/v1/users/lookup/ for obfuscated email/phone."""
        try:
            import requests
            import json

            data_payload = "signed_body=SIGNATURE." + quote_plus(
                json.dumps({"q": username, "skip_recovery": "1"}, separators=(",", ":"))
            )
            headers = {**HEADERS_LOOKUP, "Content-Length": str(len(data_payload))}

            resp = requests.post(
                "https://i.instagram.com/api/v1/users/lookup/",
                headers=headers,
                data=data_payload,
                timeout=30,
            )
            data = resp.json()
            return {"user": data, "error": None}

        except Exception as e:
            return {"user": None, "error": str(e)}

    # ─── Helpers ──────────────────────────────────────────────────────────────

    def _get_session_id(self) -> Optional[str]:
        """Get sessionid from CookieSessionManager."""
        if self._csm:
            return self._csm.get_session_id("instagram")
        return None

    def _discover_handle(self, person_name: str) -> Optional[str]:
        """Try to discover Instagram handle via DDG."""
        try:
            from search.duckduckgo_search import get_ddg_search
            ddg = get_ddg_search()
            results = ddg.search_person(person_name, site="instagram.com", max_results=3)
            for r in results:
                url = r.get("url", "")
                if "instagram.com/" in url:
                    parts = url.rstrip("/").split("/")
                    handle = parts[-1]
                    if handle and handle not in ("p", "explore", "reels", "stories"):
                        return handle
        except Exception:
            pass
        return None

    def _collect_ddg(self, person_name: str, handle: Optional[str]) -> List[Dict]:
        """Fallback: DDG site:instagram.com search."""
        try:
            from search.duckduckgo_search import get_ddg_search
            ddg = get_ddg_search()
            query = f'"{person_name}" site:instagram.com'
            raw = ddg.search(query, max_results=10)
            results = []
            for r in raw:
                url = r.get("url", "")
                if "instagram.com" not in url:
                    continue
                results.append({
                    "title": r.get("title", "Instagram"),
                    "url": url,
                    "content": r.get("body", ""),
                    "source": "instagram.com",
                    "content_type": "instagram_profile",
                    "metadata": {
                        "person_name": person_name,
                        "platform": "instagram",
                        "collected_via": "duckduckgo_fallback",
                    },
                    "quality_score": 0,
                })
            return results
        except Exception as e:
            print(f"[Instagram] DDG fallback error: {e}")
            return []

    def _format_profile(self, data: Dict, person_name: str, handle: str) -> Dict:
        """Format Instagram profile data as content dict."""
        bio = data.get("biography", "")
        full_name = data.get("full_name", person_name)
        followers = data.get("follower_count", 0)
        following = data.get("following_count", 0)
        posts = data.get("media_count", 0)
        verified = data.get("is_verified", False)
        external_url = data.get("external_url", "")
        public_email = data.get("public_email", "")
        obfuscated_email = data.get("obfuscated_email", "")
        obfuscated_phone = data.get("obfuscated_phone", "")

        content = (
            f"Instagram Profile: @{handle}\n"
            f"Name: {full_name}\n"
            f"Verified: {verified}\n"
            f"Followers: {followers:,}\n"
            f"Following: {following:,}\n"
            f"Posts: {posts:,}\n"
            f"Bio: {bio}\n"
        )
        if external_url:
            content += f"Website: {external_url}\n"
        if public_email:
            content += f"Email: {public_email}\n"
        if obfuscated_email:
            content += f"Email (obfuscated): {obfuscated_email}\n"
        if obfuscated_phone:
            content += f"Phone (obfuscated): {obfuscated_phone}\n"

        return {
            "title": f"Instagram @{handle} — {full_name}",
            "url": f"https://www.instagram.com/{handle}/",
            "content": content,
            "source": "instagram.com",
            "content_type": "instagram_profile",
            "metadata": {
                "handle": handle,
                "user_id": data.get("userID"),
                "followers": followers,
                "following": following,
                "posts": posts,
                "verified": verified,
                "person_name": person_name,
                "platform": "instagram",
                "collected_via": "instagram_private_api",
            },
            "quality_score": 0,
        }
