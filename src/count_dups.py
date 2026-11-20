import json

total = same_file = cross_file = 0
qs_with_dup = 0
for line in open("data/raw_responses.jsonl"):
    d = json.loads(line)
    if d["status"] != 200:
        continue
    seen = {}
    dup_here = 0
    for c in d["response"].get("contexts", []):
        key = (c["page"], round(c["score"], 3))
        if key in seen:
            dup_here += 1
            if seen[key] == c["source"]:
                same_file += 1
            else:
                cross_file += 1
        else:
            seen[key] = c["source"]
    total += 1
    qs_with_dup += dup_here > 0
print("responses:", total)
print("responses with at least one duplicate chunk:", qs_with_dup)
print("duplicate chunks, same file (overlapping/repeated):", same_file)
print("duplicate chunks, different file (same paper stored twice):", cross_file)