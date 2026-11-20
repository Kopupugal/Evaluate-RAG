import json
import sys
import pandas as pd

qid = sys.argv[1]
draft = pd.read_csv("data/testset_draft.csv").set_index("qid")
for line in open("data/raw_responses.jsonl"):
    d = json.loads(line)
    if d["qid"] == qid:
        r = d["response"]
        print("QUESTION:", d["question"])
        print("\nREFERENCE:", draft.loc[qid, "reference_answer"])
        print("\nSYSTEM ANSWER:", r["choices"][0]["message"]["content"][:1200])
        print("\nEXPECTED:", draft.loc[qid, "title"], "| page", draft.loc[qid, "page"])
        print("\nRETRIEVED:")
        for c in r["contexts"]:
            print(f'  {c["score"]:.3f} {c["source"]} p.{c["page"]}')