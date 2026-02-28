"""
YouTube Scraper V2 — DeepSearch V2
Discovery via scrapetube (sem API) + transcrições via youtube-transcript-api + yt-dlp fallback
"""

import os
import time
from typing import List, Dict, Optional
from urllib.parse import quote_plus


MAX_VIDEOS = int(os.getenv("YOUTUBE_MAX_VIDEOS", "30"))
TRANSCRIPT_LANGUAGES = os.getenv("YOUTUBE_TRANSCRIPT_LANGUAGES", "pt,en").split(",")


class YouTubeScraperV2:
    """
    YouTube scraper sem API key.
    Discovery: scrapetube
    Transcripts: youtube-transcript-api
    Fallback: yt-dlp ytsearch
    """

    def collect(
        self,
        person_name: str,
        max_videos: int = None,
        include_transcripts: bool = True,
    ) -> List[Dict]:
        """
        Collect YouTube videos + transcripts about a person.
        Returns list of content dicts.
        """
        max_videos = max_videos or MAX_VIDEOS
        results = []

        # Build search queries
        queries = [
            f"{person_name} interview",
            f"{person_name} talk",
            f"{person_name} podcast",
        ]

        video_ids_seen = set()
        video_metas = []

        for query in queries:
            if len(video_metas) >= max_videos:
                break

            # Strategy 1: scrapetube
            metas = self._discover_scrapetube(query, max_videos - len(video_metas))
            for m in metas:
                if m["video_id"] not in video_ids_seen:
                    video_ids_seen.add(m["video_id"])
                    video_metas.append(m)

        # Strategy 2: yt-dlp fallback if scrapetube got nothing
        if not video_metas:
            print("[YouTube] scrapetube failed, trying yt-dlp...")
            for query in queries[:1]:
                metas = self._discover_ytdlp(query, max_videos)
                for m in metas:
                    if m["video_id"] not in video_ids_seen:
                        video_ids_seen.add(m["video_id"])
                        video_metas.append(m)
            if not video_metas:
                print("[YouTube] yt-dlp fallback also failed")

        # Get transcripts
        for meta in video_metas[:max_videos]:
            content_item = {
                "title": meta.get("title", ""),
                "url": f"https://www.youtube.com/watch?v={meta['video_id']}",
                "source": "youtube.com",
                "content_type": "video",
                "metadata": {
                    "video_id": meta["video_id"],
                    "channel": meta.get("channel", ""),
                    "views": meta.get("views"),
                    "published_at": meta.get("published_at"),
                    "person_name": person_name,
                    "platform": "youtube",
                    "collected_via": "scrapetube",
                },
                "content": meta.get("title", ""),
                "quality_score": 0,
            }

            if include_transcripts:
                transcript = self._get_transcript(meta["video_id"])
                if transcript:
                    content_item["content"] = transcript
                    content_item["metadata"]["has_transcript"] = True
                else:
                    content_item["metadata"]["has_transcript"] = False

            results.append(content_item)
            time.sleep(0.5)  # polite delay

        return results

    def _discover_scrapetube(self, query: str, limit: int) -> List[Dict]:
        """Discover videos via scrapetube."""
        try:
            import scrapetube

            videos = scrapetube.get_search(query, limit=limit, sleep=2)
            results = []

            for v in videos:
                try:
                    video_id = v.get("videoId", "")
                    if not video_id:
                        continue

                    title = ""
                    title_runs = v.get("title", {}).get("runs", [])
                    if title_runs:
                        title = title_runs[0].get("text", "")

                    channel = ""
                    ch_info = v.get("longBylineText", {}).get("runs", [])
                    if ch_info:
                        channel = ch_info[0].get("text", "")

                    results.append({
                        "video_id": video_id,
                        "title": title,
                        "channel": channel,
                        "views": None,
                        "published_at": None,
                    })
                except Exception:
                    continue

            return results

        except ImportError:
            print("[YouTube] scrapetube not installed")
            return []
        except Exception as e:
            print(f"[YouTube] scrapetube error: {e}")
            return []

    def _discover_ytdlp(self, query: str, limit: int) -> List[Dict]:
        """Discover videos via yt-dlp ytsearch."""
        try:
            import yt_dlp

            ydl_opts = {
                "quiet": True,
                "no_warnings": True,
                "extract_flat": True,
                "skip_download": True,
            }

            search_query = f"ytsearch{limit}:{query}"
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(search_query, download=False)
                entries = info.get("entries", []) if info else []

            return [
                {
                    "video_id": e.get("id", ""),
                    "title": e.get("title", ""),
                    "channel": e.get("uploader", ""),
                    "views": e.get("view_count"),
                    "published_at": str(e.get("upload_date", "")),
                }
                for e in entries
                if e.get("id")
            ]

        except Exception as e:
            print(f"[YouTube] yt-dlp error: {e}")
            return []

    def _get_transcript(self, video_id: str) -> Optional[str]:
        """Get transcript for a video."""
        try:
            from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled

            transcript_list = YouTubeTranscriptApi.get_transcript(
                video_id,
                languages=TRANSCRIPT_LANGUAGES,
            )
            full_text = " ".join(segment["text"] for segment in transcript_list)
            return full_text.strip() if full_text else None

        except Exception as e:
            print(f"[YouTube] Transcript not available for {video_id}: {e}")
            return None
