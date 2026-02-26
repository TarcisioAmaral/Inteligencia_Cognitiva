import json

try:
    with open('result_steve_jobs.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    print(f"Stats: {json.dumps(data.get('stats'), indent=2)}")
    print(f"Total Content: {data.get('totalContent')}")
    
    results = data.get('results', [])
    print(f"\nRESULTS ({len(results)}):")
    for i, r in enumerate(results):
        print(f"{i+1}. {r.get('title', 'NO TITLE')} | {r.get('source', 'NO SOURCE')} | Type: {r.get('content_type', 'NO TYPE')} | Length: {len(r.get('content', ''))}")
        print(f"   URL: {r.get('url', 'NO URL')}")
except Exception as e:
    print(f"Error: {e}")
