import json
import sys
from pathlib import Path
import pandas as pd

qid = sys.argv[1]
df = pd.read_csv("data/testset_draft.csv")
r = df[df["qid"] == qid].iloc[0]
doc = json.loads((Path("data/text") / (Path(r["source_local"]).stem + ".json")).read_text())
page = next(p for p in doc["pages"] if p["page"] == r["page"])
print("Q:", r["question"])
print("REF:", r["reference_answer"])
print("QUOTE:", r["quote"])
print("VERIFIED:", r["quote_verified"], "| paper:", r["title"], "| page", r["page"])
print("\n--- PAGE TEXT ---\n")
print(page["text"][:4000])