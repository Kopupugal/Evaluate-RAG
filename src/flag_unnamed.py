import re
import pandas as pd

df = pd.read_csv("data/unnamed_questions.csv")
for _, r in df.iterrows():
    q = str(r["question"]).lower()
    qn = " ".join(re.findall(r"[a-z0-9]+", q))
    tw = re.findall(r"[a-z0-9]+", str(r["title"]).lower())
    trigrams = {" ".join(tw[i:i + 3]) for i in range(len(tw) - 2)}
    flags = []
    if any(t in qn for t in trigrams):
        flags.append("names title")
    if re.search(r"\b(the|this) (paper|study|article|work)\b", q):
        flags.append("'the paper/study'")
    if re.search(r"\bu\d{3}\b|section number|figure \d+|table \d+|page \d+", q):
        flags.append("section/figure/id")
    if flags:
        print(r["qid"], flags, "|", str(r["question"])[:100])