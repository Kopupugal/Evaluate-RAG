import json
import re
from pathlib import Path
import pandas as pd

df = pd.read_csv("data/testset_draft.csv")
PAT = re.compile(r"\bpp\.|In Proceedings|arXiv preprint|et al\.,? ?\(?\d{4}|\bvol\.|Journal of", re.I)

for _, r in df.iterrows():
    stem = Path(r["source_local"]).stem
    doc = json.loads((Path("data/text") / f"{stem}.json").read_text())
    total = len(doc["pages"])
    pos = r["page"] / total
    quote_hit = bool(PAT.search(str(r["quote"])))
    ques_hit = bool(re.search(r"\bcitation\b|\bcited\b|reference list|bibliograph", str(r["question"]), re.I))
    if (quote_hit and pos > 0.6) or ques_hit:
        print(f'{r["qid"]}  page {r["page"]}/{total}  quote_pattern={quote_hit}  question_pattern={ques_hit}')
        print("   Q:", str(r["question"])[:110])
        print("   QUOTE:", str(r["quote"])[:110])