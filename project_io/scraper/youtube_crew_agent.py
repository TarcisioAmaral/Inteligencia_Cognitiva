"""
YouTube CrewAI Agent — Intelligent YouTube Video Discovery & Transcript Extraction
Uses CrewAI agents with SerperDevTool + YoutubeVideoSearchTool to find all
relevant videos about a person and extract full transcripts.

Replaces the old youtube_transcript_service.py which was blocked by IP bans.
"""

import os
import re
import json
import hashlib
from typing import List, Dict, Optional
from dotenv import load_dotenv
from difflib import SequenceMatcher

# Load env
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
load_dotenv(env_path)

from crewai import Agent, Task, Crew, Process
from langchain_openai import ChatOpenAI
from crewai_tools import (
    SerperDevTool,
    YoutubeVideoSearchTool,
    ScrapeWebsiteTool,
)


# ─────────────────────────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────────────────────────
SERPER_API_KEY = os.getenv('SERPER_API_KEY', '')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')

os.environ['SERPER_API_KEY'] = SERPER_API_KEY
os.environ['OPENAI_API_KEY'] = OPENAI_API_KEY


# ─────────────────────────────────────────────────────────────────
# Deduplication Utilities
# ─────────────────────────────────────────────────────────────────
def _normalize_title(title: str) -> str:
    """Normalize a video title for deduplication."""
    title = title.lower().strip()
    # Remove common noise words
    noise = ['official', 'hd', 'full', 'video', '|', '-', '(', ')', '[', ']']
    for n in noise:
        title = title.replace(n, '')
    title = re.sub(r'\s+', ' ', title).strip()
    return title


def _text_fingerprint(text: str, chunk_size: int = 200) -> str:
    """Create a fingerprint of text content for similarity detection."""
    clean = re.sub(r'\s+', ' ', text.lower().strip())
    # Use first and last chunk_size chars + length as fingerprint
    sample = clean[:chunk_size] + clean[-chunk_size:] if len(clean) > chunk_size * 2 else clean
    return hashlib.md5(sample.encode()).hexdigest()


def _is_similar_title(t1: str, t2: str, threshold: float = 0.80) -> bool:
    """Check if two titles are similar enough to be considered duplicates."""
    n1, n2 = _normalize_title(t1), _normalize_title(t2)
    return SequenceMatcher(None, n1, n2).ratio() >= threshold


def _is_similar_content(c1: str, c2: str, threshold: float = 0.85) -> bool:
    """Check if two transcripts are similar enough to be considered duplicates."""
    if not c1 or not c2:
        return False
    # Quick check: if lengths differ by more than 30%, they're different
    if abs(len(c1) - len(c2)) / max(len(c1), len(c2)) > 0.30:
        return False
    # Compare fingerprints first (fast)
    if _text_fingerprint(c1) == _text_fingerprint(c2):
        return True
    # Compare first 500 chars for quick similarity
    sample1 = re.sub(r'\s+', ' ', c1[:500].lower())
    sample2 = re.sub(r'\s+', ' ', c2[:500].lower())
    return SequenceMatcher(None, sample1, sample2).ratio() >= threshold


def deduplicate_results(results: List[Dict]) -> List[Dict]:
    """
    Remove duplicate videos based on title similarity AND content similarity.
    Keeps the version with the longest transcript.
    """
    unique = []
    seen_urls = set()

    for result in results:
        url = result.get('url', '')
        title = result.get('title', '')
        transcript = result.get('transcript', '')

        # URL-level dedup
        video_id = _extract_video_id(url)
        if video_id and video_id in seen_urls:
            print(f"   [DEDUP] Skipped (same video_id): {title[:50]}")
            continue

        # Title-level dedup
        is_dup = False
        for i, existing in enumerate(unique):
            if _is_similar_title(title, existing.get('title', '')):
                # Same title — keep the one with longer transcript
                if len(transcript) > len(existing.get('transcript', '')):
                    print(f"   [DEDUP] Replacing shorter version: {existing['title'][:50]}")
                    unique[i] = result
                else:
                    print(f"   [DEDUP] Skipped (similar title): {title[:50]}")
                is_dup = True
                break

        # Content-level dedup (catches re-uploads with different titles)
        if not is_dup and transcript:
            for i, existing in enumerate(unique):
                if _is_similar_content(transcript, existing.get('transcript', '')):
                    if len(transcript) > len(existing.get('transcript', '')):
                        print(f"   [DEDUP] Replacing (identical content): {existing['title'][:50]}")
                        unique[i] = result
                    else:
                        print(f"   [DEDUP] Skipped (identical content): {title[:50]}")
                    is_dup = True
                    break

        if not is_dup:
            if video_id:
                seen_urls.add(video_id)
            unique.append(result)

    print(f"   [DEDUP] {len(results)} → {len(unique)} unique results")
    return unique


def _extract_video_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from URL."""
    if not url:
        return None
    patterns = [
        r'(?:v=|/v/|youtu\.be/)([a-zA-Z0-9_-]{11})',
        r'(?:embed/)([a-zA-Z0-9_-]{11})',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


# ─────────────────────────────────────────────────────────────────
# CrewAI Agent Setup
# ─────────────────────────────────────────────────────────────────

def _get_llm():
    """Get the LLM for CrewAI agents."""
    return ChatOpenAI(
        model_name="gpt-4o-mini",
        openai_api_key=OPENAI_API_KEY,
        temperature=0.1,
    )


def _build_search_queries(person_name: str) -> List[str]:
    """Build comprehensive search queries for a person's YouTube content."""
    return [
        f'site:youtube.com "{person_name}" interview',
        f'site:youtube.com "{person_name}" podcast',
        f'site:youtube.com "{person_name}" keynote speech',
        f'site:youtube.com "{person_name}" talk presentation',
        f'site:youtube.com "{person_name}" lecture class',
        f'site:youtube.com "{person_name}" mentoria live',
        f'site:youtube.com "{person_name}" full conversation',
    ]


def collect_youtube_transcripts(
    person_name: str,
    max_videos: int = 10,
    min_transcript_length: int = 200,
) -> Dict:
    """
    Main entry point: discovers YouTube videos about a person and extracts transcripts.

    Args:
        person_name: Name of the person to search
        max_videos: Maximum number of unique videos to collect
        min_transcript_length: Minimum transcript chars to accept

    Returns:
        Dict with keys: person_name, videos, total_videos, total_transcripts, errors
    """
    print(f"\n{'='*60}")
    print(f"[CrewAI YouTube Agent] Collecting for: {person_name}")
    print(f"{'='*60}")

    errors = []
    all_video_urls = []

    # ── Phase 1: Discover video URLs via Serper ──────────────────
    print(f"\n[Phase 1] Discovering videos via SerperDevTool...")
    try:
        serper = SerperDevTool()
        queries = _build_search_queries(person_name)

        seen_ids = set()
        for query in queries:
            try:
                raw_result = serper.run(search_query=query)
                # Parse URLs from Serper results
                urls = re.findall(
                    r'https?://(?:www\.)?youtube\.com/watch\?v=[a-zA-Z0-9_-]{11}',
                    str(raw_result)
                )
                urls += re.findall(
                    r'https?://youtu\.be/[a-zA-Z0-9_-]{11}',
                    str(raw_result)
                )

                for url in urls:
                    vid = _extract_video_id(url)
                    if vid and vid not in seen_ids:
                        seen_ids.add(vid)
                        # Normalize URL
                        normalized = f"https://www.youtube.com/watch?v={vid}"
                        all_video_urls.append(normalized)
                        print(f"   Found: {normalized}")

            except Exception as e:
                err = f"Serper query error for '{query}': {e}"
                print(f"   [ERROR] {err}")
                errors.append(err)

        print(f"   Total unique URLs discovered: {len(all_video_urls)}")

    except Exception as e:
        err = f"Serper discovery failed: {e}"
        print(f"   [ERROR] {err}")
        errors.append(err)

    if not all_video_urls:
        return {
            'person_name': person_name,
            'videos': [],
            'total_videos': 0,
            'total_transcripts': 0,
            'errors': errors or ['No videos found for this person']
        }

    # ── Phase 2: Extract transcripts via YoutubeVideoSearchTool ──
    print(f"\n[Phase 2] Extracting transcripts ({len(all_video_urls)} videos)...")

    llm = _get_llm()
    results = []

    for i, url in enumerate(all_video_urls):
        if len(results) >= max_videos:
            print(f"   Reached max_videos ({max_videos}), stopping.")
            break

        print(f"   [{i+1}/{len(all_video_urls)}] Processing: {url}")

        try:
            # Create a targeted YoutubeVideoSearchTool for this video
            yt_tool = YoutubeVideoSearchTool(youtube_video_url=url)

            # Create a minimal agent+task to extract the full transcript
            extractor = Agent(
                role="Transcript Extractor",
                goal="Extract the COMPLETE transcript text from the YouTube video. Return ONLY the raw transcript text, nothing else.",
                backstory="You are a specialist in extracting full verbatim transcripts from YouTube videos.",
                tools=[yt_tool],
                llm=llm,
                verbose=False,
                max_iter=3,
            )

            extract_task = Task(
                description=f"""Extract the FULL COMPLETE TRANSCRIPT from this YouTube video: {url}

                Instructions:
                1. Use the YouTube Video Search tool to get ALL the content from the video
                2. Search for the complete transcript using a very broad query like "full transcript"
                3. Return ONLY the raw transcript text — no summaries, no analysis, no formatting
                4. Include ALL dialogue and spoken words from the video
                5. At the very start, include the video title on the first line in format: TITLE: <title>
                6. Then the channel name: CHANNEL: <channel>
                7. Then a blank line and the full transcript text
                """,
                expected_output="The complete verbatim transcript from the YouTube video with TITLE and CHANNEL headers.",
                agent=extractor,
            )

            crew = Crew(
                agents=[extractor],
                tasks=[extract_task],
                process=Process.sequential,
                verbose=False,
            )

            result = crew.kickoff()
            transcript_text = str(result).strip()

            # Parse title and channel from the transcript output
            title = ""
            channel = ""
            clean_transcript = transcript_text

            lines = transcript_text.split('\n')
            for line in lines[:5]:
                if line.strip().startswith("TITLE:"):
                    title = line.replace("TITLE:", "").strip()
                elif line.strip().startswith("CHANNEL:"):
                    channel = line.replace("CHANNEL:", "").strip()

            # Remove TITLE/CHANNEL lines from transcript
            clean_lines = [l for l in lines if not l.strip().startswith("TITLE:") and not l.strip().startswith("CHANNEL:")]
            clean_transcript = '\n'.join(clean_lines).strip()

            if len(clean_transcript) >= min_transcript_length:
                results.append({
                    'title': title or f"Video {_extract_video_id(url)}",
                    'url': url,
                    'video_id': _extract_video_id(url),
                    'channel': channel,
                    'transcript': clean_transcript,
                    'transcript_length': len(clean_transcript),
                    'content_type': 'video',
                    'source': 'youtube.com',
                })
                print(f"      ✓ Transcript: {len(clean_transcript)} chars — {title[:50]}")
            else:
                print(f"      ✗ Transcript too short ({len(clean_transcript)} chars), skipping")

        except Exception as e:
            err = f"Transcript extraction error for {url}: {e}"
            print(f"      [ERROR] {err}")
            errors.append(err)

    # ── Phase 3: Deduplicate ─────────────────────────────────────
    print(f"\n[Phase 3] Deduplicating results...")
    unique_results = deduplicate_results(results)

    total_transcripts = sum(1 for r in unique_results if r.get('transcript'))

    print(f"\n{'='*60}")
    print(f"[CrewAI YouTube Agent] Complete!")
    print(f"   Videos processed: {len(all_video_urls)}")
    print(f"   Unique results: {len(unique_results)}")
    print(f"   With transcripts: {total_transcripts}")
    print(f"   Errors: {len(errors)}")
    print(f"{'='*60}")

    return {
        'person_name': person_name,
        'videos': unique_results,
        'total_videos': len(unique_results),
        'total_transcripts': total_transcripts,
        'errors': errors,
    }


def format_for_etl(data: Dict) -> List[Dict]:
    """
    Format CrewAI YouTube results for the ETL pipeline.
    Compatible with the existing collect_full endpoint format.
    """
    contents = []

    for video in data.get('videos', []):
        if not video.get('transcript'):
            continue

        raw_text = f"""TITLE: {video.get('title', '')}
CHANNEL: {video.get('channel', '')}
URL: {video.get('url', '')}
VIDEO ID: {video.get('video_id', '')}

TRANSCRIPT:
{video.get('transcript', '')}""".strip()

        contents.append({
            'title': video['title'],
            'url': video['url'],
            'content': raw_text,
            'source': 'youtube.com',
            'content_type': 'video',
            'metadata': {
                'video_id': video.get('video_id'),
                'channel': video.get('channel'),
                'platform': 'youtube',
                'person_name': data.get('person_name'),
                'transcript_length': video.get('transcript_length', 0),
                'extraction_method': 'crewai_agent',
            }
        })

    return contents


# ─────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import sys

    person = sys.argv[1] if len(sys.argv) > 1 else "Steve Jobs"
    max_vids = int(sys.argv[2]) if len(sys.argv) > 2 else 5

    data = collect_youtube_transcripts(person, max_videos=max_vids)

    print(f"\n{'='*60}")
    print(f"Results for: {data['person_name']}")
    print(f"Total Videos: {data['total_videos']}")
    print(f"With Transcripts: {data['total_transcripts']}")
    print(f"Errors: {len(data['errors'])}")
    print(f"{'='*60}")

    for video in data['videos'][:5]:
        print(f"\n[VIDEO] {video['title']}")
        print(f"   Channel: {video['channel']}")
        print(f"   URL: {video['url']}")
        print(f"   Transcript: {video['transcript_length']} chars")
        if video['transcript']:
            print(f"   Preview: {video['transcript'][:200]}...")

    # Export
    output_file = f"crewai_youtube_{person.replace(' ', '_').lower()}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"\n[SAVED] Data exported to: {output_file}")
