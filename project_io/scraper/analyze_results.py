import json
import sys

# Read from stdin or file
if len(sys.argv) > 1:
    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        d = json.load(f)
else:
    d = json.load(sys.stdin)

print('=== ANALISE DE CONTEUDO ===')
print(f'Stats: {json.dumps(d.get("stats", {}), indent=2)}')
print(f'Total Content: {d.get("totalContent")}')

for i, r in enumerate(d.get('results', [])[:8]):
    print(f'\n--- Resultado {i+1} ---')
    print(f'Title: {r.get("title", "")[:80]}')
    print(f'Source: {r.get("source", "")}')
    print(f'Content Type: {r.get("content_type", "")}')
    content = r.get('content', '')
    print(f'Content Length: {len(content)} chars')
    if len(content) > 100:
        print(f'Content Preview: {content[:300]}...')
    else:
        print(f'Content: {content}')
