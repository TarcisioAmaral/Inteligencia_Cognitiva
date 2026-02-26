import sys
import os
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
load_dotenv(env_path)

# Ensure we can import from current dir
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from youtube_transcript_service import YouTubeTranscriptService
    
    svc = YouTubeTranscriptService()
    print("Testing YouTube Search for STEVE JOBS...")
    videos, queries = svc.search_videos_by_person("STEVE JOBS", max_results=10)
    
    print(f"Videos found: {len(videos)}")
    for v in videos:
        print(f" - {v.get('title')} ({v.get('video_id')})")
        
    print("\nTesting collect_person_videos...")
    result = svc.collect_person_videos("STEVE JOBS", max_videos=5)
    print(f"Total Videos: {result.total_videos}")
    print(f"Total Transcripts: {result.total_transcripts}")
    print(f"Search Queries: {result.search_queries}")
    for v in result.videos:
        print(f" - {v.title} | Has Transcript: {bool(v.transcript)}")
except Exception as e:
    import traceback
    traceback.print_exc()
