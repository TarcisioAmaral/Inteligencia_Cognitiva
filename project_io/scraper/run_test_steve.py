import requests
import json

payload = {
    "personName": "STEVE JOBS",
    "maxResults": 5,
    "includeYouTube": True,
    "saveToDb": False
}

print("Sending request to /collect/full ...")
r = requests.post("http://localhost:5000/collect/full", json=payload, timeout=300)
print(f"Status: {r.status_code}")

data = r.json()

# Save full result
with open("result_steve_jobs_v2.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
print("Saved to result_steve_jobs_v2.json")

stats = data.get("stats", {})
print(f"\n=== STATS ===")
print(json.dumps(stats, indent=2))

print(f"\nTotal content items: {data.get('totalContent')}")
print(f"\n=== RESULTS ===")
for i, item in enumerate(data.get("results", [])):
    ct = item.get("content_type", "?")
    title = item.get("title", "")[:60]
    source = item.get("source", "?")
    content_len = len(item.get("content", ""))
    print(f"  {i+1}. [{ct}] {title} (source: {source}, {content_len} chars)")
