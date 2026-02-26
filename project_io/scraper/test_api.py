import requests

api_key = 'AIzaSyBkSVgVHMOVFDYgmVwUfK8pMvYwKW0sA2s'
url = 'https://www.googleapis.com/youtube/v3/search'
params = {
    'part': 'snippet',
    'q': 'Naval Ravikant interview',
    'type': 'video',
    'maxResults': 3,
    'key': api_key
}

print(f"Testing YouTube API...")
print(f"URL: {url}")
print(f"Params: {params}")

response = requests.get(url, params=params)
print(f"Status: {response.status_code}")

data = response.json()
print(f"Response keys: {list(data.keys())}")

if 'items' in data:
    print(f"Found {len(data['items'])} videos")
    for item in data['items']:
        print(f"  - {item['snippet']['title'][:50]}")
elif 'error' in data:
    print(f"API Error: {data['error']}")
