import json
import sys

recs = {}
for line in open("data/raw_responses.jsonl"):
    d = json.loads(line)
    recs[d["qid"]] = d

r = recs[sys.argv[1]]
resp = r["response"]
print("Q:", r["question"])
print("A:", resp["choices"][0]["message"]["content"][:1500])
print()
for c in resp.get("contexts", []):
    print(f'{c["score"]:.3f}  {c["source"]}  p.{c["page"]}')