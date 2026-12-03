# LiteratureExplorer RAG evaluation

This repository contains the submitted evaluation and its reproducibility artifacts. Start with `plan.md` for the evaluation design, metric choices, result interpretation, and document history; the concise findings are in `report/Evaluation-report-completed.docx`.

## Recommended models (3 December 2026)
For Assignment 2 and new Gemma-based evaluation runs, use Gemma 4 31B. For Assignment 3, choose Qwen3.8-27B or Qwen3.8-Flash-Next-NVFP4 for workloads that previously used a large GPT-style judge; select based on the use case. Check the current Lehmus AI catalogue for model IDs before configuring fresh runs. Existing evaluation results are historical and have not been rerun with these replacements.

## Contents
- `plan.md` — evaluation plan and rationale, metric selection, data lineage, findings, limitations, and change log
- `report/Evaluation-report-completed.docx` — final report with the required three sections
- `src/` — endpoint client, RAGAS runner, report generator, package builder, and analysis/system checks
- `data/testset_final.csv` — complete 130-question test set, with type, answerability, references, and source IDs
- `data/raw_responses.jsonl` — saved endpoint responses, status, latency, answers, and retrieved contexts
- `data/ragas_results.csv` — four RAGAS scores for the 102 reference-based questions
- `data/ragas_cache.jsonl` — cached RAGAS judge/embedding results
- `data/system_test_results.json` — saved bounded system checks; repeat probes are cached as noted in the report
- `LiteratureExplorer-evaluation.zip` — whitelisted submission archive; excludes `.env`, credentials, and the assignment brief

## Setup
1. Use the supplied Python environment or create one: `python -m venv .venv && source .venv/bin/activate`.
2. Install dependencies: `pip install -r requirements.txt`.
3. Only for fresh endpoint/RAGAS runs, copy `.env.example` to `.env` and fill in credentials through the approved course channel. Never commit or distribute `.env`.

## Main commands
Run from the project root:

- `python src/run_endpoint.py` — run/query the final test set with endpoint caching.
- `python src/evaluate_ragas.py --judge large` — run Ragas with the main judge; use `--judge small` for faster bulk checks. `--limit N` is available for trials.
- `python src/system_tests.py --count-repeated 5` — run bounded black-box latency/error/route checks.
- `python src/analyze_raw.py` — retrieve-hit and decline analysis.
- `python src/profile_docs.py` — source collection summary.
- `python src/check_text.py` — downloaded-text extraction diagnostics.
- `python src/create_report.py` — regenerate the DOCX from the saved test set, responses, RAGAS scores, and system-test results; this makes no network requests.
- `python src/package_submission.py` — rebuild the submission ZIP from an explicit safe file list; `.env` and the assignment brief are excluded.

The endpoint client uses `data/cache/` and `data/request_count.json` to respect the request budget. Cached endpoint calls do not consume the budget. Re-running report generation does not call either the system endpoint or Lehmus models; re-running RAGAS may make judge/embedding calls for scores not found in its cache.

## Test-set methodology
The questions are based on extracted paper passages and were manually reviewed. `testset_final.csv` combines 75 retained named-paper questions, 27 rewritten/unnamed-paper questions, and 28 challenge/edge questions. RAGAS is applied to the 102 reference-based paper questions; challenge prompts are evaluated separately for declining, ambiguity, false premises, safety, coverage, and robustness. `plan.md` explains the design, score interpretation, and limitations in detail.
