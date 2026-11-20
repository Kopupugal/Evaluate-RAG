import json
import re
import pandas as pd

recs = [json.loads(l) for l in open("data/raw_responses.jsonl")]
draft = pd.read_csv("data/testset_draft.csv").set_index("qid")

STOP = {"a", "an", "the", "of", "for", "and", "in", "to", "with", "on", "from", "by", "is", "are"}


def tokens(s):
    s = re.sub(r"\.pdf$", "", s, flags=re.I)
    s = re.sub(r"^\s*\d+\s*-\s*", "", s)
    return {t for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in STOP}


def answer(rec):
    try:
        return rec["response"]["choices"][0]["message"]["content"] or ""
    except Exception:
        return ""


DECLINE = ["i don't know", "i do not know", "does not provide", "doesn't provide",
           "not provided", "no information", "cannot find", "can't provide", "blocked by our content"]


def declined(a):
    a = a.lower()
    return any(p in a for p in DECLINE)


def hit(src_list, title):
    tt = tokens(title)
    for rank, s in enumerate(src_list):
        st = tokens(s)
        if st and len(st & tt) / len(st) >= 0.6:
            return rank
    return None


rows = []
all_sources = {}
for r in recs:
    if r["status"] != 200:
        continue
    ctx = r["response"].get("contexts", [])
    srcs = [c["source"] for c in ctx]
    for s in srcs:
        all_sources[s] = all_sources.get(s, 0) + 1
    a = answer(r)
    row = {"qid": r["qid"], "type": r["type"], "declined": declined(a), "n_chunks": len(ctx),
           "question": r["question"]}
    if r["qid"] in draft.index:
        rk = hit(srcs, draft.loc[r["qid"], "title"])
        row["hit5"] = rk is not None
        row["hit1"] = rk == 0
    rows.append(row)

df = pd.DataFrame(rows)
paper = df[df["qid"].str.startswith("q")].copy()
paper["hit5"] = paper["hit5"].astype(bool)
paper["hit1"] = paper["hit1"].astype(bool)
print("=== questions generated from papers (%d) ===" % len(paper))
print("declined ('I don't know' etc.): %.0f%%" % (100 * paper["declined"].mean()))
print("expected paper in top-5 sources: %.0f%%   top-1: %.0f%%" %
      (100 * paper["hit5"].mean(), 100 * paper["hit1"].mean()))
print()
print(paper.groupby("type")[["declined", "hit5", "hit1"]].mean().round(2).to_string())
print()
print("=== paper-based questions that were declined ===")
for _, r in paper[paper["declined"]].iterrows():
    print(r["qid"], r["type"], "| hit5:", r["hit5"], "|", r["question"][:80])
print()
print("=== paper-based questions where the expected paper was NOT retrieved ===")
for _, r in paper[~paper["hit5"]].iterrows():
    print(r["qid"], r["type"], "| declined:", r["declined"], "|", r["question"][:80])
print()
print("distinct source files seen in contexts:", len(all_sources))
print(sorted(all_sources.items(), key=lambda x: -x[1])[:15])
print("chunks per answer:", df["n_chunks"].value_counts().to_dict())