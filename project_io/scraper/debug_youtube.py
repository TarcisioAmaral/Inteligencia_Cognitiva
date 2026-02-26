"""
Debug script to test YouTube service directly
"""
import os
import sys
import requests

# Add scraper to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
from dotenv import load_dotenv
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.env')
print(f"Loading .env from: {env_path}")
print(f"File exists: {os.path.exists(env_path)}")

load_dotenv(env_path)

# Check API key
api_key = os.getenv('YOUTUBE_API_KEY')
print(f"YOUTUBE_API_KEY: {'Found' if api_key else 'NOT FOUND'}")
if api_key:
    print(f"API Key prefix: {api_key[:15]}...")

# Test direct API call first
print("\n=== Testing direct YouTube API call ===")
try:
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        'part': 'snippet',
        'q': '"Naval Ravikant" interview',
        'type': 'video',
        'maxResults': 3,
        'order': 'relevance',
        'key': api_key
    }
    
    print(f"URL: {url}")
    print(f"Query: {params['q']}")
    
    response = requests.get(url, params=params)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        items = data.get('items', [])
        print(f"Items found: {len(items)}")
        
        for i, item in enumerate(items[:3]):
            video_id = item['id']['videoId']
            title = item['snippet']['title']
            print(f"  {i+1}. {title[:50]}... (ID: {video_id})")
    else:
        print(f"Error: {response.text}")
        
except Exception as e:
    print(f"Direct API error: {e}")
    import traceback
    traceback.print_exc()

# Now test the service
print("\n=== Testing YouTubeTranscriptService ===")
try:
    from youtube_transcript_service import YouTubeTranscriptService
    
    print("\nCreating YouTube service...")
    service = YouTubeTranscriptService()
    
    print("\nSearching for videos...")
    videos, queries = service.search_videos_by_person("Naval Ravikant", max_results=5)
    
    print(f"\nFound {len(videos)} videos")
    print(f"Queries used: {queries}")
    
    if videos:
        print("\nFirst video:")
        print(f"  Title: {videos[0]['title']}")
        print(f"  ID: {videos[0]['video_id']}")
        
        print("\nGetting transcript for first video...")
        transcript = service.get_transcript(videos[0]['video_id'])
        print(f"  Transcript length: {len(transcript.get('transcript', ''))}")
        print(f"  Language: {transcript.get('language')}")
        if transcript.get('error'):
            print(f"  Error: {transcript.get('error')}")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
