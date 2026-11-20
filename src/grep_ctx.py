import json
import sys

qid, word = sys.argv[1], sys.argv[2].lower()
for line in open("data/raw_responses.jsonl"):
    d = json.loads(line)
    if d["qid"] == qid:
        for c in d["response"]["contexts"]:
            t = c["text"]
            i = t.lower().find(word)
            print(c["source"], "p.", c["page"], "| found" if i >= 0 else "| not found")
            if i >= 0:
                print("   ...", t[max(0, i - 150): i + 250].replace("\n", " "), "...")