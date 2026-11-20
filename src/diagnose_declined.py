import json
import re
import pandas as pd

draft = pd.read_csv("data/testset_draft.csv").set_index("qid")
recs = {}
for line in open("data/raw_responses.jsonl"):
    d = json.loads(line)
    recs[d["qid"]] = d

DECLINE = ["i don't know", "i do not know", "does not provide", "doesn't provide",
           "not provided", "no information", "cannot find", "can't provide",
           "blocked by our content"]


def toks(s):
    return re.findall(r"[a-z0-9]+", str(s).lower())


def shingles(t, n=4):
    return {tuple(t[i:i + n]) for i in range(len(t) - n + 1)}


rows = []
for qid, d in draft.iterrows():
    r = recs.get(qid)
    if not r or r["status"] != 200:
        continue
    resp = r["response"]
    ans = (resp["choices"][0]["message"]["content"] or "").lower()
    ctx_text = " ".join(c["text"] for c in resp.get("contexts", []))
    q_sh = shingles(toks(d["quote"]))
    if not q_sh:
        continue
    cov = len(q_sh & shingles(toks(ctx_text))) / len(q_sh)
    rows.append({"qid": qid, "type": d["type"], "declined": any(p in ans for p in DECLINE),
                 "evidence_retrieved": cov >= 0.5, "coverage": round(cov, 2),
                 "question": d["question"][:80]})

df = pd.DataFrame(rows)
print("questions checked:", len(df))
print()
print(pd.crosstab(df["declined"], df["evidence_retrieved"],
                  rownames=["declined"], colnames=["evidence in retrieved chunks"]))
print()
print("evidence retrieved by type:")
print(df.groupby("type")["evidence_retrieved"].mean().round(2).to_string())
print()
print("=== GENERATOR REFUSALS: evidence was retrieved but the answer declined ===")
for _, r in df[df["declined"] & df["evidence_retrieved"]].iterrows():
    print(r["qid"], r["coverage"], r["type"], "|", r["question"])
print()
print("=== RETRIEVAL GAPS: evidence not retrieved ===")
for _, r in df[~df["evidence_retrieved"]].iterrows():
    print(r["qid"], r["coverage"], "declined" if r["declined"] else "answered", "|", r["question"])