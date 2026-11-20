import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import AsyncOpenAI
from ragas.embeddings import OpenAIEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import (
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    Faithfulness,
)

load_dotenv()
ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw_responses.jsonl"
TESTSET_PATH = ROOT / "data" / "testset_reviewed.csv"
HARD_PATH = ROOT / "data" / "hard_questions.csv"
UNNAMED_PATH = ROOT / "data" / "unnamed_questions.csv"
OUTPUT_PATH = ROOT / "data" / "ragas_results.csv"
CACHE_PATH = ROOT / "data" / "ragas_cache.jsonl"


def answer(rec):
    try:
        return rec["response"]["choices"][0]["message"]["content"] or ""
    except Exception:
        return ""


def contexts(rec):
    return [str(c.get("text", "")) for c in rec.get("response", {}).get("contexts", [])]


def load_testset():
    reviewed = pd.read_csv(TESTSET_PATH, dtype=object).fillna("")
    reviewed = reviewed[reviewed["keep"] != "0"]
    reviewed["answerable"] = reviewed["qid"].map(lambda _: True)

    hard = pd.read_csv(HARD_PATH, dtype=object).fillna("")
    hard = hard.rename(columns={"answerable": "answerable"})

    unnamed = pd.read_csv(UNNAMED_PATH, dtype=object).fillna("")

    q_rows = []
    for _, r in reviewed.iterrows():
        q_rows.append({
            "qid": r["qid"], "type": r["type"], "question": r["question"],
            "reference_answer": r["reference_answer"], "source_local": r["source_local"],
            "page": r["page"], "answerable": True,
        })
    for _, r in hard.iterrows():
        q_rows.append({
            "qid": r["qid"], "type": r["type"], "question": r["question"],
            "reference_answer": r["reference_answer"], "source_local": "",
            "page": "", "answerable": False,
        })
    for _, r in unnamed.iterrows():
        q_rows.append({
            "qid": r["qid"], "type": r["type"], "question": r["question"],
            "reference_answer": r["reference_answer"], "source_local": r["source_local"],
            "page": r["page"], "answerable": True,
        })

    testset = pd.DataFrame(q_rows)
    final_path = ROOT / "data" / "testset_final.csv"
    testset.to_csv(final_path, index=False)
    return testset


def load_cache():
    cache = {}
    if CACHE_PATH.exists():
        for line in CACHE_PATH.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                cache[(rec["key"])] = rec["value"]
    return cache


def cache_key(model, metric, qid, question, reference, response, contexts):
    payload = json.dumps({
        "model": model, "metric": metric, "qid": qid, "question": question,
        "reference": reference, "response": response, "contexts": contexts,
    }, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="Evaluate only the first N answerable rows")
    ap.add_argument("--judge", choices=["small", "large"], default="large")
    args = ap.parse_args()

    testset = load_testset()
    raws = [json.loads(line) for line in RAW_PATH.read_text().splitlines() if line.strip()]
    raw_by_qid = {r["qid"]: r for r in raws}

    judge_model = os.environ["JUDGE_MODEL_SMALL" if args.judge == "small" else "JUDGE_MODEL_LARGE"]
    judge_client = AsyncOpenAI(base_url=os.environ["JUDGE_BASE_URL"], api_key=os.environ["JUDGE_API_KEY"], timeout=60)
    embedding_client = AsyncOpenAI(base_url=os.environ["JUDGE_BASE_URL"], api_key=os.environ["JUDGE_API_KEY"], timeout=60)

    llm = llm_factory(judge_model, provider="openai", client=judge_client)
    embeddings = OpenAIEmbeddings(client=embedding_client, model=os.environ["EMBED_MODEL"])

    metrics = {
        "faithfulness": Faithfulness(llm=llm),
        "answer_relevancy": AnswerRelevancy(llm=llm, embeddings=embeddings),
        "context_precision": ContextPrecision(llm=llm),
        "context_recall": ContextRecall(llm=llm),
    }

    rows = testset[testset["answerable"].fillna(False)].copy()
    if args.limit:
        rows = rows.head(args.limit)

    cache = load_cache()
    results = []
    semaphore = asyncio.Semaphore(4)

    async def evaluate_one(metric_name, metric, row, raw):
        question = str(row["question"])
        reference = str(row["reference_answer"])
        response = answer(raw)
        retrieved = contexts(raw)
        key = cache_key(judge_model, metric_name, str(row["qid"]), question, reference, response, retrieved)
        if key in cache:
            return float(cache[key])

        async with semaphore:
            if metric_name == "faithfulness":
                result = await metric.ascore(question, response, retrieved)
            elif metric_name == "answer_relevancy":
                result = await metric.ascore(question, response)
            elif metric_name == "context_precision":
                result = await metric.ascore(question, reference, retrieved)
            else:
                result = await metric.ascore(question, retrieved, reference)

        value = float(result.value)
        cache[key] = value
        with CACHE_PATH.open("a") as f:
            f.write(json.dumps({"key": key, "value": value}, ensure_ascii=False) + "\n")
        return value

    for i, (_, row) in enumerate(rows.iterrows(), 1):
        raw = raw_by_qid.get(row["qid"])
        if raw is None or raw.get("status") != 200:
            continue
        scores = {"qid": row["qid"], "type": row["type"], "question": row["question"]}
        for name, metric in metrics.items():
            try:
                scores[name] = await evaluate_one(name, metric, row, raw)
            except Exception as e:
                scores[name] = None
                scores[f"{name}_error"] = f"{type(e).__name__}: {str(e)[:200]}"
        results.append(scores)
        pd.DataFrame(results).to_csv(OUTPUT_PATH, index=False)
        print(f"{i}/{len(rows)} {row['qid']}", flush=True)

    print(f"Wrote {OUTPUT_PATH} with {len(results)} rows")


if __name__ == "__main__":
    asyncio.run(main())
