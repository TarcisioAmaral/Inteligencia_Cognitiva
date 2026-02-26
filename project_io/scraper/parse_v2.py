import json

with open("result_steve_jobs_v2.json", "r", encoding="utf-8") as f:
    d = json.load(f)

with open("steve_v2_summary.txt", "w", encoding="utf-8") as out:
    out.write("=== STATS ===\n")
    out.write(json.dumps(d.get("stats"), indent=2) + "\n")
    out.write("\nTotal content items: " + str(d.get("totalContent")) + "\n")
    out.write("\n=== RESULTS ===\n")
    for i, item in enumerate(d.get("results", [])):
        ct = item.get("content_type", "?")
        title = item.get("title", "")[:70]
        source = item.get("source", "?")
        content_len = len(item.get("content", ""))
        out.write("  " + str(i+1) + ". [" + ct + "] " + title + " (source: " + source + ", " + str(content_len) + " chars)\n")

print("Done. See steve_v2_summary.txt")
