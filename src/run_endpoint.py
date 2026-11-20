import json
import time
import statistics
import pandas as pd
from client import call

draft = pd.read_csv("data/testset_draft.csv")
keep = pd.to_numeric(draft["keep"], errors="coerce").fillna(1) != 0
draft = draft[keep][["qid", "type", "question", "reference_answer"]]
hard = pd.read_csv("data/hard_questions.csv")[["qid", "type", "question", "reference_answer"]]
tests = pd.concat([draft, hard], ignore_index=True)

records = []
for i, r in tests.iterrows():
    res = call("/v1/chat/completions",
               {"messages": [{"role": "user", "content": r["question"]}]})
    records.append({
        "qid": r["qid"], "type": r["type"], "question": r["question"],
        "status": res["status"], "latency_s": res["latency_s"],
        "cached": res["cached"], "response": res.get("response"),
    })
    if not res["cached"]:
        time.sleep(1)
    print(f"{i + 1}/{len(tests)} {r['qid']} status={res['status']} "
          f"latency={res['latency_s']:.1f}s cached={res['cached']}", flush=True)

with open("data/raw_responses.jsonl", "w") as f:
    for rec in records:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

ok = [x for x in records if x["status"] == 200]
lat = sorted(x["latency_s"] for x in ok if not x["cached"])
print("\nstatus counts:", pd.Series([x["status"] for x in records]).value_counts().to_dict())
if lat:
    print("latency median %.1fs, p95 %.1fs, max %.1fs" %
          (statistics.median(lat), lat[int(0.95 * (len(lat) - 1))], lat[-1]))

print("\nHARD QUESTIONS, first 200 chars of the answer:")
for x in records:
    if x["qid"].startswith("h") and x["status"] == 200:
        ans = x["response"]["choices"][0]["message"]["content"]
        print(f"- {x['qid']} [{x['type']}] {x['question'][:60]}\n    -> {ans[:200]!r}")