"""
YouTube Transcript Service for PROJECT_IO
Extracts transcripts from YouTube videos using youtube-transcript-api
"""

import os
import re
import json
import time
import asyncio
import tempfile
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from urllib.parse import quote_plus, urlparse, parse_qs
from pathlib import Path

# YouTube Transcript API
try:
    from youtube_transcript_api import YouTubeTranscriptApi
    from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound, YouTubeRequestFailed
    TRANSCRIPT_API_AVAILABLE = True
except ImportError:
    TRANSCRIPT_API_AVAILABLE = False
    print("Warning: youtube-transcript-api not installed. Run: pip install youtube-transcript-api")

# YouTube Data API
import requests


TRANSCRIPT_SITES = [
    "tactiq.io",
    "sonix.ai",
    "otter.ai",
    "rev.com",
    "scribie.com"
]

WHISPER_MODEL = os.getenv('WHISPER_MODEL', 'base')
WHISPERX_URL = os.getenv('WHISPERX_URL', 'http://localhost:9000')


@dataclass
class YouTubeVideo:
    """Represents a YouTube video with transcript"""
    video_id: str
    title: str
    description: str
    channel_title: str
    published_at: str
    transcript: str
    transcript_language: str
    url: str
    duration: Optional[str] = None
    view_count: Optional[int] = None
    thumbnail_url: Optional[str] = None


@dataclass
class PersonYouTubeData:
    """Complete YouTube data for a person"""
    person_name: str
    videos: List[YouTubeVideo]
    total_videos: int
    total_transcripts: int
    search_queries: List[str]
    search_errors: List[str] = None


class YouTubeTranscriptService:
    """
    Service for extracting YouTube transcripts and video data.
    Uses YouTube Data API for search and youtube-transcript-api for transcripts.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('YOUTUBE_API_KEY')
        print(f"[YouTubeTranscriptService] INIT - API Key: {'Found' if self.api_key else 'NOT FOUND'}")
        if self.api_key:
            print(f"[YouTubeTranscriptService] API Key prefix: {self.api_key[:15]}...")
        if not self.api_key:
            raise ValueError("YouTube API key required. Set YOUTUBE_API_KEY environment variable.")
        
        self.base_url = "https://www.googleapis.com/youtube/v3"
        self._quota_exceeded = False

    def check_api_key(self) -> Dict[str, Any]:
        """Diagnostic: test if the YouTube API key is valid and has quota."""
        result = {
            'api_key_set': bool(self.api_key),
            'api_key_prefix': self.api_key[:10] + '...' if self.api_key else None,
            'status': 'unknown',
            'error': None,
            'quota_exceeded': False,
            'transcript_api_available': TRANSCRIPT_API_AVAILABLE
        }
        
        if not self.api_key:
            result['status'] = 'error'
            result['error'] = 'YOUTUBE_API_KEY not set'
            return result
        
        try:
            # Minimal API call to test key validity (costs 1 quota unit)
            url = f"{self.base_url}/search"
            params = {
                'part': 'snippet',
                'q': 'test',
                'type': 'video',
                'maxResults': 1,
                'key': self.api_key
            }
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                result['status'] = 'ok'
                result['total_results'] = data.get('pageInfo', {}).get('totalResults', 0)
            elif response.status_code == 403:
                error_data = response.json().get('error', {})
                errors = error_data.get('errors', [{}])
                reason = errors[0].get('reason', 'unknown') if errors else 'unknown'
                result['status'] = 'error'
                result['error'] = f"403 - {reason}: {error_data.get('message', '')[:200]}"
                result['quota_exceeded'] = reason in ('quotaExceeded', 'dailyLimitExceeded', 'rateLimitExceeded')
                result['reason'] = reason
            elif response.status_code == 400:
                result['status'] = 'error'
                result['error'] = f"400 - Bad request (key may be invalid): {response.text[:200]}"
            else:
                result['status'] = 'error'
                result['error'] = f"{response.status_code}: {response.text[:200]}"
        except requests.exceptions.Timeout:
            result['status'] = 'error'
            result['error'] = 'Timeout connecting to YouTube API'
        except Exception as e:
            result['status'] = 'error'
            result['error'] = str(e)
        
        return result

    def search_videos_by_person(
        self, 
        person_name: str, 
        max_results: int = 20,
        search_types: List[str] = None
    ):
        """
        Search for videos about a person using multiple query types.
        
        Args:
            person_name: Name of the person to search
            max_results: Maximum results per query
            search_types: Types of searches to perform
            
        Returns:
            Tuple of (videos_list, queries_used, errors_list)
        """
        if search_types is None:
            # Use fewer search types to conserve API quota
            search_types = ['interview', 'podcast']
        
        all_videos = {}
        queries_used = []
        errors = []
        quota_exceeded = False
        
        for search_type in search_types:
            if quota_exceeded:
                break
                
            query = f'"{person_name}" {search_type}'
            queries_used.append(query)
            
            try:
                videos = self._search_youtube(query, max_results // len(search_types))
                for video in videos:
                    # Deduplicate by video_id
                    if video['video_id'] not in all_videos:
                        all_videos[video['video_id']] = video
                
                time.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                error_msg = str(e)
                if 'quota' in error_msg.lower() or '403' in error_msg:
                    print(f"      [WARN] YouTube API quota exceeded, stopping search")
                    quota_exceeded = True
                    errors.append(f"YouTube API quota exceeded: {error_msg}")
                else:
                    print(f"      [ERROR] Error searching for '{query}': {e}")
                    errors.append(f"YouTube search error for '{query}': {error_msg}")
                continue
        
        return list(all_videos.values()), queries_used, errors

    def _search_youtube(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search YouTube using the Data API"""
        if self._quota_exceeded:
            print(f"      [SKIP] Quota already exceeded, skipping search for: {query}")
            return []
        
        url = f"{self.base_url}/search"
        params = {
            'part': 'snippet',
            'q': query,
            'type': 'video',
            'maxResults': max_results,
            'order': 'relevance',
            'key': self.api_key
        }
        
        print(f"      [DEBUG] Searching YouTube API: {query}")
        
        try:
            response = requests.get(url, params=params, timeout=15)
        except requests.exceptions.Timeout:
            print(f"      [ERROR] YouTube API request timed out")
            return []
        except requests.exceptions.ConnectionError as e:
            print(f"      [ERROR] YouTube API connection error: {e}")
            return []
        
        print(f"      [DEBUG] Response status: {response.status_code}")
        
        if response.status_code == 403:
            error_data = response.json() if response.text else {}
            error_obj = error_data.get('error', {})
            error_msg = error_obj.get('message', 'Quota exceeded')
            errors = error_obj.get('errors', [{}])
            reason = errors[0].get('reason', 'unknown') if errors else 'unknown'
            
            print(f"      [ERROR] YouTube API 403 — reason: {reason}")
            print(f"      [ERROR] Message: {error_msg[:200]}")
            
            if reason in ('quotaExceeded', 'dailyLimitExceeded', 'rateLimitExceeded'):
                self._quota_exceeded = True
                print(f"      [WARN] ▸ Quota exceeded. All subsequent YouTube API calls will be skipped.")
            elif reason == 'keyInvalid':
                self._quota_exceeded = True  # no point retrying with invalid key
                print(f"      [WARN] ▸ API key is INVALID. Check YOUTUBE_API_KEY in .env")
            
            raise Exception(f"YouTube API {reason}: {error_msg}")
        
        if response.status_code != 200:
            print(f"      [ERROR] YouTube API {response.status_code}: {response.text[:200]}")
            return []
            
        data = response.json()
        items = data.get('items', [])
        total = data.get('pageInfo', {}).get('totalResults', 0)
        print(f"      [DEBUG] API returned {len(items)} items (totalResults: {total})")
        
        if len(items) == 0 and total == 0:
            print(f"      [WARN] YouTube API returned 0 results for: {query}")
            print(f"      [WARN] This may indicate quota exhaustion or an API issue")
        
        videos = []
        video_ids = []
        
        for item in items:
            video_id = item['id']['videoId']
            snippet = item['snippet']
            
            videos.append({
                'video_id': video_id,
                'title': snippet.get('title', ''),
                'description': snippet.get('description', ''),
                'channel_title': snippet.get('channelTitle', ''),
                'published_at': snippet.get('publishedAt', ''),
                'thumbnail_url': snippet.get('thumbnails', {}).get('high', {}).get('url', '')
            })
            video_ids.append(video_id)
        
        # Get additional video details (duration, view count)
        if video_ids:
            details = self._get_video_details(video_ids)
            for video in videos:
                vid = video['video_id']
                if vid in details:
                    video.update(details[vid])
        
        return videos

    def _get_video_details(self, video_ids: List[str]) -> Dict[str, Dict]:
        """Get additional details for videos (duration, view count)"""
        url = f"{self.base_url}/videos"
        params = {
            'part': 'contentDetails,statistics',
            'id': ','.join(video_ids),
            'key': self.api_key
        }
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            details = {}
            for item in data.get('items', []):
                vid = item['id']
                content_details = item.get('contentDetails', {})
                statistics = item.get('statistics', {})
                
                details[vid] = {
                    'duration': content_details.get('duration', ''),
                    'view_count': int(statistics.get('viewCount', 0))
                }
            
            return details
            
        except Exception as e:
            print(f"Error getting video details: {e}")
            return {}

    def get_transcript(self, video_id: str, languages: List[str] = None) -> Dict[str, Any]:
        """
        Get transcript for a YouTube video.
        Uses two strategies:
          1) Simple fetch (auto-selects best transcript)
          2) Fallback: list → find manually created → find generated → any
        
        Args:
            video_id: YouTube video ID
            languages: Preferred languages (default: ['en', 'pt', 'es'])
            
        Returns:
            Dictionary with transcript text and metadata
        """
        if not TRANSCRIPT_API_AVAILABLE:
            print(f"      [TRANSCRIPT] youtube-transcript-api NOT installed")
            return {
                'transcript': '',
                'language': None,
                'error': 'youtube-transcript-api not installed. Run: pip install youtube-transcript-api'
            }
        
        if languages is None:
            languages = ['en', 'pt', 'es', 'en-US', 'en-GB', 'pt-BR']
        
        api = YouTubeTranscriptApi()
        
        # ── Strategy 1: Simple fetch (most common case) ──
        try:
            fetched = api.fetch(video_id, languages=languages)
            full_text = ' '.join([snippet.text for snippet in fetched])
            full_text = self._clean_transcript(full_text)
            
            if full_text and len(full_text) > 50:
                print(f"      [TRANSCRIPT] OK via simple fetch ({len(full_text)} chars, lang={fetched.language})")
                return {
                    'transcript': full_text,
                    'language': fetched.language_code,
                    'is_auto_generated': fetched.is_generated,
                    'segments_count': len(fetched)
                }
        except Exception as e:
            print(f"      [TRANSCRIPT] Simple fetch failed for {video_id}: {type(e).__name__}: {e}")
        
        # ── Strategy 2: List + find specific transcript ──
        # Try the new API first (youtube-transcript-api >= 4.0), then fall back to old API
        try:
            # NEW API: YouTubeTranscriptApi.list_transcripts(video_id)
            try:
                transcript_list = api.list_transcripts(video_id)
            except AttributeError:
                # OLD API: api.list(video_id) - for older versions
                transcript_list = api.list(video_id)
            
            transcript = None
            language_used = None
            
            # First try manually created transcripts
            for lang in languages:
                try:
                    transcript = transcript_list.find_manually_created_transcript([lang])
                    language_used = lang
                    print(f"      [TRANSCRIPT] Found manual transcript in '{lang}'")
                    break
                except Exception:
                    continue
            
            # If no manual transcript, try generated
            if not transcript:
                for lang in languages:
                    try:
                        transcript = transcript_list.find_generated_transcript([lang])
                        language_used = lang
                        print(f"      [TRANSCRIPT] Found generated transcript in '{lang}'")
                        break
                    except Exception:
                        continue
            
            # If still no transcript, try any available
            if not transcript:
                try:
                    all_transcripts = list(transcript_list)
                    if all_transcripts:
                        transcript = all_transcripts[0]
                        language_used = transcript.language_code
                        print(f"      [TRANSCRIPT] Using first available transcript in '{language_used}'")
                except Exception as e:
                    print(f"      [TRANSCRIPT] Could not list transcripts: {e}")
            
            if transcript:
                fetched_transcript = transcript.fetch()
                
                # FetchedTranscript is iterable — iterate directly for snippets
                full_text = ' '.join([snippet.text for snippet in fetched_transcript])
                full_text = self._clean_transcript(full_text)
                
                print(f"      [TRANSCRIPT] OK via list+find ({len(full_text)} chars)")
                return {
                    'transcript': full_text,
                    'language': language_used,
                    'is_auto_generated': transcript.is_generated,
                    'segments_count': len(fetched_transcript)
                }
            
            print(f"      [TRANSCRIPT] No transcript found for video {video_id}")
            return {
                'transcript': '',
                'language': None,
                'error': 'No transcript available in any language'
            }
            
        except TranscriptsDisabled:
            print(f"      [TRANSCRIPT] Transcripts DISABLED for video {video_id}")
            return {
                'transcript': '',
                'language': None,
                'error': 'Transcripts disabled for this video'
            }
        except NoTranscriptFound:
            print(f"      [TRANSCRIPT] No transcript found for video {video_id}")
            return {
                'transcript': '',
                'language': None,
                'error': 'No transcript found for this video'
            }
        except AttributeError as e:
            # Handle API version mismatch
            if 'list' in str(e):
                print(f"      [TRANSCRIPT] API version mismatch, trying yt-dlp fallback for {video_id}")
                return self._get_transcript_ytdlp(video_id)
            print(f"      [TRANSCRIPT] Unexpected attribute error for {video_id}: {type(e).__name__}: {e}")
            return {
                'transcript': '',
                'language': None,
                'error': f'{type(e).__name__}: {str(e)}'
            }
        except YouTubeRequestFailed as e:
            # Rate limiting or other YouTube errors - try yt-dlp fallback
            error_msg = str(e)
            if 'Too Many Requests' in error_msg or '429' in error_msg:
                print(f"      [TRANSCRIPT] YouTube rate limited, trying yt-dlp fallback for {video_id}")
                return self._get_transcript_ytdlp(video_id)
            print(f"      [TRANSCRIPT] YouTube request failed for {video_id}: {type(e).__name__}: {e}")
            return {
                'transcript': '',
                'language': None,
                'error': f'{type(e).__name__}: {str(e)}'
            }
        except Exception as e:
            print(f"      [TRANSCRIPT] Unexpected error for {video_id}: {type(e).__name__}: {e}")
            return {
                'transcript': '',
                'language': None,
                'error': f'{type(e).__name__}: {str(e)}'
            }

    def _get_transcript_ytdlp(self, video_id: str) -> Dict[str, Any]:
        """
        Fallback: Get transcript using yt-dlp.
        """
        try:
            import yt_dlp
            
            ydl_opts = {
                'skip_download': True,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': ['en', 'pt', 'es'],
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(f'https://www.youtube.com/watch?v={video_id}', download=False)
                
                # Try to get subtitles
                subtitles = info.get('subtitles') or info.get('automatic_captions')
                
                if subtitles:
                    # Get the best available language
                    for lang in ['en', 'pt', 'es']:
                        if lang in subtitles:
                            sub_data = subtitles[lang]
                            if isinstance(sub_data, list) and len(sub_data) > 0:
                                # Download the subtitle file
                                sub_url = sub_data[0].get('url')
                                if sub_url:
                                    import requests
                                    resp = requests.get(sub_url)
                                    if resp.status_code == 200:
                                        import json
                                        sub_json = resp.json()
                                        full_text = ' '.join([entry.get('text', '') for entry in sub_json])
                                        full_text = self._clean_transcript(full_text)
                                        
                                        print(f"      [TRANSCRIPT] OK via yt-dlp ({len(full_text)} chars, lang={lang})")
                                        return {
                                            'transcript': full_text,
                                            'language': lang,
                                            'is_auto_generated': 'automatic_captions' in info.get('subtitles', {}),
                                            'segments_count': len(sub_json)
                                        }
                    
                    # Try first available language
                    first_lang = list(subtitles.keys())[0]
                    sub_data = subtitles[first_lang]
                    if isinstance(sub_data, list) and len(sub_data) > 0:
                        sub_url = sub_data[0].get('url')
                        if sub_url:
                            import requests
                            resp = requests.get(sub_url)
                            if resp.status_code == 200:
                                import json
                                sub_json = resp.json()
                                full_text = ' '.join([entry.get('text', '') for entry in sub_json])
                                full_text = self._clean_transcript(full_text)
                                
                                print(f"      [TRANSCRIPT] OK via yt-dlp ({len(full_text)} chars, lang={first_lang})")
                                return {
                                    'transcript': full_text,
                                    'language': first_lang,
                                    'is_auto_generated': True,
                                    'segments_count': len(sub_json)
                                }
                
            print(f"      [TRANSCRIPT] No subtitles found via yt-dlp for {video_id}")
            return {
                'transcript': '',
                'language': None,
                'error': 'No subtitles available via yt-dlp'
            }
            
        except ImportError:
            print(f"      [TRANSCRIPT] yt-dlp not installed")
            return {
                'transcript': '',
                'language': None,
                'error': 'yt-dlp not installed'
            }
        except Exception as e:
            print(f"      [TRANSCRIPT] yt-dlp error for {video_id}: {type(e).__name__}: {e}")
            return {
                'transcript': '',
                'language': None,
                'error': f'{type(e).__name__}: {str(e)}'
            }

    def _get_transcript_whisper(self, video_url: str, video_id: str) -> Dict[str, Any]:
        """
        LAYER 2: Transcreve áudio usando WhisperX via Docker API.
        Baixa o áudio com yt-dlp e envia para WhisperX API.
        """
        try:
            import yt_dlp
            import httpx

            print(f"      [TRANSCRIPT] Layer 2: Downloading audio for {video_id}")

            with tempfile.TemporaryDirectory() as tmpdir:
                audio_path = os.path.join(tmpdir, f"audio_{video_id}.mp3")

                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': audio_path.replace('.mp3', '.%(ext)s'),
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '192',
                    }],
                    'quiet': True,
                    'no_warnings': True,
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(video_url, download=True)
                    downloaded_path = ydl.prepare_filename(info).replace('.webm', '.mp3').replace('.m4a', '.mp3')

                    if not os.path.exists(downloaded_path):
                        import glob
                        matches = glob.glob(os.path.join(tmpdir, f"audio_{video_id}.*"))
                        if matches:
                            downloaded_path = matches[0]
                        else:
                            raise FileNotFoundError(f"Audio file not found for {video_id}")

                print(f"      [TRANSCRIPT] Layer 2: Sending to WhisperX at {WHISPERX_URL}")

                with open(downloaded_path, 'rb') as audio_file:
                    files = {'audio_file': audio_file}
                    response = httpx.post(
                        f"{WHISPERX_URL}/asr",
                        files=files,
                        timeout=300
                    )

                if response.status_code != 200:
                    print(f"      [TRANSCRIPT] Layer 2: WhisperX API error: {response.status_code} - {response.text}")
                    return {
                        'transcript': '',
                        'language': None,
                        'error': f'WhisperX API error: {response.status_code}'
                    }

                result = response.json()
                full_text = self._clean_transcript(result.get('text', ''))

                print(f"      [TRANSCRIPT] Layer 2 OK via WhisperX ({len(full_text)} chars)")
                return {
                    'transcript': full_text,
                    'language': result.get('language', 'unknown'),
                    'is_auto_generated': True,
                    'segments_count': len(result.get('segments', []))
                }

        except ImportError as e:
            missing = 'httpx' if 'httpx' in str(e) else 'yt-dlp'
            print(f"      [TRANSCRIPT] Layer 2: {missing} not installed")
            return {
                'transcript': '',
                'language': None,
                'error': f'{missing} not installed'
            }
        except Exception as e:
            print(f"      [TRANSCRIPT] Layer 2 error for {video_id}: {type(e).__name__}: {e}")
            return {
                'transcript': '',
                'language': None,
                'error': f'{type(e).__name__}: {str(e)}'
            }

    async def _get_transcript_layer3(self, video_title: str, video_id: str) -> Dict[str, Any]:
        """
        LAYER 3: Busca transcrição em sites de terceiros.
        """
        try:
            from duckduckgo_search import DDGS
            from crawl4ai import AsyncWebCrawler

            print(f"      [TRANSCRIPT] Layer 3: Searching third-party sites for {video_id}")

            site_query = " OR ".join([f"site:{site}" for site in TRANSCRIPT_SITES])
            query = f'"{video_title}" transcript {site_query}'

            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=5))

            if not results:
                print(f"      [TRANSCRIPT] Layer 3: No results found")
                return {
                    'transcript': '',
                    'language': None,
                    'error': 'No third-party transcript found'
                }

            async with AsyncWebCrawler() as crawler:
                for result in results:
                    url = result.get('href')
                    if not url:
                        continue

                    try:
                        crawl_result = await crawler.arun(url=url)
                        if crawl_result and crawl_result.markdown:
                            text = self._clean_transcript(crawl_result.markdown)
                            if len(text) > 100:
                                print(f"      [TRANSCRIPT] Layer 3 OK via {url[:50]} ({len(text)} chars)")
                                return {
                                    'transcript': text,
                                    'language': None,
                                    'is_auto_generated': True,
                                    'source_url': url
                                }
                    except Exception as e:
                        print(f"      [TRANSCRIPT] Layer 3: Failed to crawl {url}: {e}")
                        continue

            return {
                'transcript': '',
                'language': None,
                'error': 'Could not extract from any third-party site'
            }

        except ImportError as e:
            missing = 'duckduckgo-search' if 'duckduckgo' in str(e) else 'crawl4ai'
            print(f"      [TRANSCRIPT] Layer 3: {missing} not installed")
            return {
                'transcript': '',
                'language': None,
                'error': f'{missing} not installed'
            }
        except Exception as e:
            print(f"      [TRANSCRIPT] Layer 3 error for {video_id}: {type(e).__name__}: {e}")
            return {
                'transcript': '',
                'language': None,
                'error': f'{type(e).__name__}: {str(e)}'
            }

    def get_transcript_3layer(
        self,
        video_id: str,
        video_url: str = None,
        video_title: str = None,
        languages: List[str] = None
    ) -> Dict[str, Any]:
        """
        Orquestrador de 3 camadas para obter transcrição.
        
        Layer 1: youtube-transcript-api (legendas automáticas/manuais)
        Layer 2: yt-dlp + Whisper local (transcrição de áudio)
        Layer 3: Busca em sites de terceiros
        
        Args:
            video_id: YouTube video ID
            video_url: Full YouTube URL (required for Layer 2)
            video_title: Video title (required for Layer 3)
            languages: Preferred languages for Layer 1
            
        Returns:
            Dictionary with transcript, source, and layer info
        """
        if video_url is None:
            video_url = f"https://www.youtube.com/watch?v={video_id}"
        if video_title is None:
            video_title = ""

        print(f"      [TRANSCRIPT] Starting 3-layer transcript for {video_id}")

        result = self.get_transcript(video_id, languages)
        if result.get('transcript') and len(result.get('transcript', '')) > 50:
            result['layer'] = 1
            result['source'] = 'youtube-transcript-api'
            return result

        if video_url:
            result = self._get_transcript_whisper(video_url, video_id)
            if result.get('transcript') and len(result.get('transcript', '')) > 50:
                result['layer'] = 2
                result['source'] = 'whisper-local'
                return result

        if video_title:
            result = asyncio.run(self._get_transcript_layer3(video_title, video_id))
            if result.get('transcript') and len(result.get('transcript', '')) > 50:
                result['layer'] = 3
                result['source'] = 'third-party-site'
                return result

        return {
            'transcript': '',
            'language': None,
            'layer': None,
            'source': None,
            'error': 'All 3 layers failed to extract transcript'
        }

    def _clean_transcript(self, text: str) -> str:
        """Clean and normalize transcript text"""
        # Remove music/sound indicators
        text = re.sub(r'\[Music\]', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\[Applause\]', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\[.*?\]', '', text)
        
        # Remove filler words repetition
        text = re.sub(r'\b(um|uh|er|ah)\b', '', text, flags=re.IGNORECASE)
        
        # Fix spacing
        text = re.sub(r'\s+', ' ', text)
        
        # Fix punctuation
        text = re.sub(r'\s+([.,!?])', r'\1', text)
        
        return text.strip()

    def collect_person_videos(
        self,
        person_name: str,
        max_videos: int = 20,
        include_transcripts: bool = True,
        min_transcript_length: int = 500
    ) -> PersonYouTubeData:
        """
        Complete collection of YouTube videos and transcripts for a person.
        
        Args:
            person_name: Name of the person
            max_videos: Maximum number of videos to collect
            include_transcripts: Whether to extract transcripts
            min_transcript_length: Minimum transcript length to include
            
        Returns:
            PersonYouTubeData with all collected information
        """
        print(f"\n[YouTube] Collecting YouTube data for: {person_name}")
        
        # Search for videos
        videos_data, queries, search_errors = self.search_videos_by_person(person_name, max_videos)
        print(f"   Found {len(videos_data)} unique videos")
        if search_errors:
            print(f"   [WARN] Search errors: {search_errors}")
        
        videos = []
        transcripts_count = 0
        
        for i, video_data in enumerate(videos_data[:max_videos]):
            video_id = video_data['video_id']
            print(f"   Processing {i+1}/{min(len(videos_data), max_videos)}: {video_data['title'][:50]}...")
            
            transcript_data = {'transcript': '', 'language': None}
            
            if include_transcripts:
                transcript_data = self.get_transcript_3layer(
                    video_id=video_id,
                    video_url=video_data.get('url', f"https://www.youtube.com/watch?v={video_id}"),
                    video_title=video_data.get('title', '')
                )
                
                if transcript_data.get('error'):
                    error_msg = transcript_data['error']
                    print(f"      [!] Transcript error: {error_msg}")
                    if 'TooManyRequests' in error_msg or 'blocked by YouTube' in error_msg:
                        raise Exception(f"YouTube IP Blocked/TooManyRequests: {error_msg}")
                
                # Skip videos with very short transcripts
                if len(transcript_data.get('transcript', '')) < min_transcript_length:
                    print(f"      [!] Transcript too short, skipping...")
                    continue
                
                transcripts_count += 1
                layer = transcript_data.get('layer', '?')
                source = transcript_data.get('source', 'unknown')
                print(f"      [OK] Transcript extracted ({len(transcript_data['transcript'])} chars, layer={layer}, source={source})")
            
            video = YouTubeVideo(
                video_id=video_id,
                title=video_data['title'],
                description=video_data['description'],
                channel_title=video_data['channel_title'],
                published_at=video_data['published_at'],
                transcript=transcript_data.get('transcript', ''),
                transcript_language=transcript_data.get('language'),
                url=f"https://www.youtube.com/watch?v={video_id}",
                duration=video_data.get('duration'),
                view_count=video_data.get('view_count'),
                thumbnail_url=video_data.get('thumbnail_url')
            )
            videos.append(video)
            
            time.sleep(0.3)  # Rate limiting
        
        print(f"\n[OK] Collection complete: {len(videos)} videos, {transcripts_count} transcripts")
        
        return PersonYouTubeData(
            person_name=person_name,
            videos=videos,
            total_videos=len(videos),
            total_transcripts=transcripts_count,
            search_queries=queries,
            search_errors=search_errors or []
        )

    def format_for_etl(self, data: PersonYouTubeData) -> List[Dict[str, Any]]:
        """
        Format YouTube data for ETL pipeline.
        
        Returns a list of content items ready for the collection service.
        """
        contents = []
        
        for video in data.videos:
            if not video.transcript:
                continue
            
            # Combine all information
            raw_text = f"""
TITLE: {video.title}
CHANNEL: {video.channel_title}
PUBLISHED: {video.published_at}
URL: {video.url}
VIDEO ID: {video.video_id}

DESCRIPTION:
{video.description}

TRANSCRIPT:
{video.transcript}
            """.strip()
            
            contents.append({
                'raw_text': raw_text,
                'source_type': 'video',
                'source_url': video.url,
                'title': video.title,
                'author': video.channel_title,
                'metadata': {
                    'video_id': video.video_id,
                    'platform': 'youtube',
                    'published_at': video.published_at,
                    'transcript_language': video.transcript_language,
                    'duration': video.duration,
                    'view_count': video.view_count,
                    'person_name': data.person_name
                }
            })
        
        return contents


# CLI interface
if __name__ == '__main__':
    import sys
    
    person = sys.argv[1] if len(sys.argv) > 1 else "Naval Ravikant"
    max_videos = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    
    service = YouTubeTranscriptService()
    data = service.collect_person_videos(person, max_videos=max_videos)
    
    print(f"\n{'='*60}")
    print(f"YouTube Data for: {data.person_name}")
    print(f"Total Videos: {data.total_videos}")
    print(f"With Transcripts: {data.total_transcripts}")
    print(f"{'='*60}")
    
    for video in data.videos[:5]:
        print(f"\n[VIDEO] {video.title}")
        print(f"   Channel: {video.channel_title}")
        print(f"   URL: {video.url}")
        print(f"   Transcript: {len(video.transcript)} chars")
        if video.transcript:
            print(f"   Preview: {video.transcript[:200]}...")
    
    # Export to JSON
    output_file = f"youtube_{person.replace(' ', '_').lower()}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(asdict(data), f, indent=2, ensure_ascii=False)
    print(f"\n[SAVED] Data exported to: {output_file}")
