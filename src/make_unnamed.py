import json
import os
import random
import re

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(base_url=os.environ["JUDGE_BASE_URL"], api_key=os.environ["JUDGE_API_KEY"])
MODEL = os.environ["JUDGE_MODEL_LARGE"]

df = pd.read_csv("data/testset_reviewed.csv", dtype=object).fillna("")
df = df[df["keep"] != "0"]

rng = random.Random(42)
parts = []
for t, g in df.groupby("type"):
    idx = list(g.index)
    rng.shuffle(idx)
    parts.append(g.loc[idx[:8]])
sel = pd.concat(parts)

PROMPT = """Rewrite the question below the way a real user would ask it WITHOUT knowing the paper's title.

Rules:
- Remove the paper title and the paper's own names for its systems, benchmarks, methods and datasets. Describe them briefly by what they do instead, for example "a method where an LLM first writes a hypothetical document".
- Keep exactly the same information request, so the reference answer stays correct. Do not add facts and do not hint at the answer.
- One or two sentences, natural wording.

Paper title (for your reference only, do not use it): {title}
Original question: {question}
Reference answer: {ref}

Return only JSON: {{"question": "..."}}"""

rows = []
for _, r in sel.iterrows():
    try:
        resp = client.chat.completions.create(
            model=MODEL, temperature=0.5, max_tokens=800,
            messages=[{"role": "user", "content": PROMPT.format(
                title=r["title"], question=r["question"], ref=r["reference_answer"])}],
        )
        m = re.search(r"\{.*\}", resp.choices[0].message.content or "", re.S)
        q = json.loads(m.group(0))["question"].strip()
    except Exception as e:
        print("FAILED", r["qid"], type(e).__name__)
        continue
    rows.append({
        "qid": f"u{len(rows) + 1:03d}", "orig_qid": r["qid"], "type": "unnamed",
        "orig_type": r["type"], "question": q, "reference_answer": r["reference_answer"],
        "title": r["title"], "source_local": r["source_local"], "page": r["page"],
        "quote": r["quote"],
    })
    print(f'{r["qid"]} -> u{len(rows):03d}\n   OLD: {r["question"][:100]}\n   NEW: {q[:100]}', flush=True)

pd.DataFrame(rows).to_csv("data/unnamed_questions.csv", index=False)
print("\nwritten:", len(rows))