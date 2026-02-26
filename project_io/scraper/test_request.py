import requests
import json

# Test the YouTube transcripts endpoint
url = "http://localhost:5000/youtube/transcripts"
payload = {
    "personName": "Naval Ravikant",
    "maxVideos": 3,
    "minTranscriptLength": 100  # Lower minimum to test
}

print(f"Sending request to {url}")
print(f"Payload: {json.dumps(payload)}")

response = requests.post(url, json=payload)
print(f"Status: {response.status_code}")

data = response.json()
print(f"Total videos: {data.get('totalVideos')}")
print(f"Total transcripts: {data.get('totalTranscripts')}")

if data.get('videos'):
    for video in data['videos'][:2]:
        print(f"\nVideo: {video['title']}")
        print(f"  Transcript length: {len(video.get('transcript', ''))}")
        print(f"  URL: {video['url']}")
else:
    print(f"Full response: {json.dumps(data, indent=2, ensure_ascii=False)}")
