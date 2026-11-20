# LiteratureExplorer RAG evaluation

## Contents
- `src/` — endpoint client, test-set generation, Ragas runner, and black-box system checks
- `data/testset_final.csv` — complete 130-question test set used for the external evaluation
- `data/raw_responses.jsonl` — cached endpoint responses (status, latency, answer, and retrieved contexts)
- `data/ragas_results.csv` — Ragas output per answerable question
- `data/ragas_cache.jsonl` — cached judge/embedding results

## Setup
1. Use the supplied Python environment or create one: `python -m venv .venv && source .venv/bin/activate`.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and fill in the endpoint and Lehmus credentials. Never commit `.env`.

## Main commands
Run from the project root:

- `python src/run_endpoint.py` — run/query the final test set with endpoint caching.
- `python src/evaluate_ragas.py --judge large` — run Ragas with the main judge; use `--judge small` for faster bulk checks. `--limit N` is available for trials.
- `python src/system_tests.py --count-repeated 5` — run bounded black-box latency/error/route checks.
- `python src/analyze_raw.py` — retrieve-hit and decline analysis.
- `python src/profile_docs.py` — source collection summary.
- `python src/check_text.py` — downloaded-text extraction diagnostics.

The scripts use `data/cache/` and `data/request_count.json` to respect the endpoint request budget. Cached endpoint calls do not consume the budget.

## Test-set methodology
The generated questions are based on extracted paper passages and were manually reviewed. `testset_final.csv` combines 75 kept paper questions, 27 rewritten/unnamed-paper questions, and 28 edge/capability questions. Ragas is applied only to the 102 questions with defensible reference answers; the 28 edge questions test declining, ambiguity, false premises, safety, coverage, and multilingual robustness.
