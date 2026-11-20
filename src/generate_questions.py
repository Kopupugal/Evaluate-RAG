import argparse
import json
import os
import random
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(base_url=os.environ["JUDGE_BASE_URL"], api_key=os.environ["JUDGE_API_KEY"])
MODEL = os.environ["JUDGE_MODEL_LARGE"]

TYPES = {
    "single-fact": "ask about one specific fact, method detail or finding stated in the passage",
    "numerical": "ask for a specific number, percentage, count, size or setting stated in the passage",
    "definition": "ask what a specific term, component or concept means or does, as described in the passage",
    "paraphrased": "ask in casual everyday wording that avoids the passage's technical keywords, "
                   "as a student who only half remembers the topic would",
}
ORDER = list(TYPES)
RAW = Path("data/generated_raw.jsonl")
SYSTEM = ("You write evaluation questions for a RAG system over scientific papers on AI engineering. "
          "Respond with a single JSON object and nothing else.")


def make_prompt(title, page, qtype, passage):
    return f"""Paper title: {title}
Page: {page}
Question type: {qtype} - {TYPES[qtype]}

Passage:
\"\"\"{passage}\"\"\"

Rules:
- The question must be answerable from the passage alone, with a specific answer.
- It must stand alone. Name the specific system, method or study it is about, because the knowledge base holds about 180 papers and "What learning rate was used?" would be ambiguous. (For the paraphrased type, describe it loosely but still make clear which work is meant.)
- Never say "in this passage", "in the text" or "according to the excerpt".
- Prefer details from the middle of the passage, not the headline claim.
- reference_answer: 1-3 sentences, using only facts stated in the passage.
- supporting_quote: an exact span copied from the passage, at most 40 words.
- If the passage has no suitable content (references, boilerplate, only tables of numbers), return {{"skip": true}}.

Return JSON: {{"question": "...", "reference_answer": "...", "supporting_quote": "..."}}"""


def norm(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def candidate_pages(pages):
    out = []
    for p in pages:
        t = p["text"]
        if len(t) < 1500:
            continue
        if t.lower().count("arxiv") > 8 or t.lstrip().lower().startswith("references"):
            continue
        out.append(p)
    return out


def pick_pages(pages, k, rng):
    cands = candidate_pages(pages)
    if not cands:
        return []
    n = len(cands)
    chosen = []
    for i in range(k):
        lo = i * n // k
        hi = max((i + 1) * n // k, lo + 1)
        chosen.append(rng.choice(cands[lo:hi]))
    return chosen


def ask(title, page, qtype, passage):
    r = client.chat.completions.create(
        model=MODEL, temperature=0.7, max_tokens=1500,
        messages=[{"role": "system", "content": SYSTEM},
                  {"role": "user", "content": make_prompt(title, page, qtype, passage)}],
    )
    text = r.choices[0].message.content or ""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def load_done():
    done = {}
    if RAW.exists():
        for line in RAW.read_text().splitlines():
            if line.strip():
                d = json.loads(line)
                done[d["id"]] = d
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-paper", type=int, default=3)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--limit", type=int, default=None, help="only first N papers (for a trial run)")
    args = ap.parse_args()

    files = sorted(Path("data/text").glob("*.json"))
    if args.limit:
        files = files[: args.limit]
    done = load_done()

    for pi, f in enumerate(files):
        doc = json.loads(f.read_text())
        rng = random.Random(f"{args.seed}-{f.stem}")
        chosen = pick_pages(doc["pages"], args.per_paper, rng)
        for k, page in enumerate(chosen):
            qid = f"{f.stem}-{k}"
            if qid in done:
                continue
            qtype = ORDER[(pi * args.per_paper + k) % len(ORDER)]
            passage = page["text"][:3500]
            try:
                res = ask(doc["title"], page["page"], qtype, passage)
            except Exception as e:
                print("ERROR", qid, type(e).__name__, str(e)[:100])
                continue
            if res is None:
                print("unparsable, will retry next run:", qid)
                continue
            rec = {"id": qid, "title": doc["title"], "source_local": doc["file"],
                   "page": page["page"], "type": qtype}
            if res.get("skip"):
                rec["skip"] = True
            else:
                quote = str(res.get("supporting_quote", ""))
                rec.update({
                    "question": res.get("question", ""),
                    "reference_answer": res.get("reference_answer", ""),
                    "quote": quote,
                    "quote_verified": bool(quote) and norm(quote) in norm(page["text"]),
                })
            with RAW.open("a") as out:
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            done[qid] = rec
            print("done", qid, qtype, flush=True)

    rows = [d for d in done.values() if not d.get("skip")]
    df = pd.DataFrame(rows).sort_values("id")
    df.insert(0, "qid", [f"q{i + 1:03d}" for i in range(len(df))])
    df["keep"] = ""
    df["notes"] = ""
    df.to_csv("data/testset_draft.csv", index=False)
    print("\nquestions in draft:", len(df))
    print(df["type"].value_counts().to_string())
    print("quote verified:", int(df["quote_verified"].sum()), "of", len(df))


if __name__ == "__main__":
    main()