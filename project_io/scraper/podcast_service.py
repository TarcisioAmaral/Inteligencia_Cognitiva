"""
Podcast Service — RSS + Whisper Transcription
ROI altíssimo: 1h de podcast = ~8.000 palavras de conteúdo rico
"""

import os
import tempfile
import requests
import feedparser


class PodcastService:
    def __init__(self):
        self._whisper_model = None

    def _get_whisper_model(self):
        """Lazy-load Whisper model (heavy dependency)."""
        if self._whisper_model is None:
            try:
                import whisper
                model_name = os.getenv('WHISPER_MODEL', 'medium')
                self._whisper_model = whisper.load_model(model_name)
            except ImportError:
                print("[PodcastService] whisper not installed. Audio transcription disabled.")
                print("  Install with: pip install openai-whisper")
                return None
        return self._whisper_model

    def collect_own_podcast(self, rss_url: str, person_id: str) -> list[dict]:
        """
        OPÇÃO A: Pessoa TEM um podcast próprio — extrai todos os episódios via RSS.
        """
        feed = feedparser.parse(rss_url)
        episodes = []

        for entry in feed.entries:
            audio_url = self._extract_audio_url(entry)
            transcript = ''

            if audio_url:
                transcript = self._transcribe_audio(audio_url)

            episodes.append({
                'person_id': person_id,
                'source_type': 'podcast',
                'source_url': entry.get('link', rss_url),
                'title': entry.get('title', 'Untitled Episode'),
                'raw_text': transcript or entry.get('summary', ''),
                'metadata': {
                    'title': entry.get('title'),
                    'published': entry.get('published'),
                    'duration': entry.get('itunes_duration'),
                    'episode_type': 'own_show',
                    'rss_url': rss_url,
                    'has_transcript': bool(transcript)
                }
            })

        return episodes

    def find_guest_appearances(self, person_name: str) -> list[dict]:
        """
        OPÇÃO B: Pessoa apareceu COMO GUEST em outros podcasts.
        Usa Listen Notes API para encontrar aparições.
        Tier gratuito: 200 req/mês — suficiente para discovery.
        """
        api_key = os.getenv('LISTEN_NOTES_API_KEY')
        if not api_key:
            print("[PodcastService] LISTEN_NOTES_API_KEY not set. Skipping guest appearances.")
            return []

        try:
            r = requests.get(
                'https://listen-api.listennotes.com/api/v2/search',
                params={
                    'q': person_name,
                    'type': 'episode',
                    'language': 'Portuguese,English'
                },
                headers={'X-ListenAPI-Key': api_key},
                timeout=15
            )
            return r.json().get('results', [])
        except Exception as e:
            print(f"[PodcastService] Listen Notes search failed: {e}")
            return []

    def _extract_audio_url(self, entry) -> str | None:
        """Extract audio URL from RSS entry."""
        # Check enclosures (standard podcast RSS)
        if hasattr(entry, 'enclosures') and entry.enclosures:
            for enc in entry.enclosures:
                if 'audio' in enc.get('type', ''):
                    return enc.get('href')

        # Check links
        if hasattr(entry, 'links'):
            for link in entry.links:
                if 'audio' in link.get('type', ''):
                    return link.get('href')

        return None

    def _transcribe_audio(self, audio_url: str) -> str:
        """Download and transcribe audio using Whisper."""
        model = self._get_whisper_model()
        if not model:
            return ''

        try:
            # Download audio
            response = requests.get(audio_url, timeout=120, stream=True)
            if response.status_code != 200:
                return ''

            with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                tmp_path = f.name

            # Transcribe
            language = os.getenv('WHISPER_LANGUAGE', 'pt')
            result = model.transcribe(tmp_path, language=language)

            # Cleanup
            os.unlink(tmp_path)

            return result.get('text', '')
        except Exception as e:
            print(f"[PodcastService] Transcription failed: {e}")
            return ''
