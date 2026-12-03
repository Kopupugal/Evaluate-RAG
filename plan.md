# Evaluation plan and execution record

> **Record status:** This document consolidates the plan and decisions used for the completed evaluation. It was written after the evaluation to make the reasoning and artifact trail explicit; it is not presented as a timestamped planning note from before execution.
## 1. Objective and evaluation plan

The assignment asks for two kinds of evidence: (1) evaluate answer/retrieval outputs with RAGAS, and (2) test the RAG API as a black box. The plan was therefore to keep output quality and system behavior distinct:

1. **Understand the collection.** Use the supplied document list and available extracted paper text to inspect coverage and support question creation.
2. **Build a varied, reference-backed test set.** Generate candidate questions from paper passages, manually review/retain questions, add rewritten questions that do not name the paper, and add challenge prompts for out-of-scope requests, missing evidence, ambiguity, false premises, multi-document questions, multilingual input, typos, adversarial behavior, safety, and collection-wide coverage.
3. **Run bounded black-box checks.** Query the chat endpoint for the test set and save its answer, status, latency, and retrieved contexts. Also check the retrieval-only route, malformed-input handling, context count, source coverage, and latency without stress testing.
4. **Score only answerable, reference-based cases with RAGAS.** Save per-question metric outputs and judge/embedding cache records so results can be inspected without repeating model calls.
5. **Interpret and report.** Separate answer quality, evidence retrieval, endpoint behavior, concrete failures, and evaluation limitations. Provide prioritized recommendations and package the code and artifacts.

## 2. Test-set construction and data lineage

The final set in `data/testset_final.csv` contains **130 prompts**:

- **75 retained named-paper questions:** reviewed against source passages; their source paper, page, reference answer, and review details are present in `data/testset_reviewed.csv`.
- **27 unnamed-paper rewrites:** paper-based questions rewritten without naming the source, in `data/unnamed_questions.csv`.
- **28 challenge/edge prompts:** in `data/hard_questions.csv`; used to inspect behavior outside the straightforward reference-answer RAGAS subset.

The 102 named/unnamed paper questions have reference answers and are the rows evaluated by RAGAS. The 28 challenge prompts are assessed separately rather than treated as reference-answer quality scores. The final CSV carries question type, answerability, reference answer, source-local identifier, and page where applicable; the review CSV retains source title, quote, quote-verification, keep/drop, and notes.

`data/raw_responses.jsonl` is the saved endpoint response set (one record per final question). It preserves the response status, latency, answer, and contexts. `data/ragas_results.csv` contains the four metric scores for each of the 102 reference-based questions; `data/ragas_cache.jsonl` stores cached judge/embedding results.

## 3. RAGAS metric selection

The selected metrics answer different questions about the RAG pipeline. Scores are on a 0–1 scale; they are diagnostic signals, not universal pass thresholds.

| Metric | What it evaluates here | Why selected | Main caveat |
|---|---|---|---|
| **Faithfulness** | Whether generated answer claims are supported by retrieved contexts | Directly probes grounding/hallucination risk using the answer and actual retrieved passages | A grounded answer can still be incomplete or wrong if the context/reference is wrong; it is not a human correctness verdict |
| **Answer Relevancy** | Whether the response addresses the user question | Measures answer-to-question alignment, complementary to grounding | Depends on the LLM judge and the configured embedding model; relevance is not factual correctness |
| **Context Precision** | Whether retrieved contexts are relevant to the reference answer and ranked usefully | Diagnoses retrieval noise/order, not just answer wording | Depends on reference quality and the judge’s relevance decisions |
| **Context Recall** | Whether retrieved contexts cover information needed for the reference answer | Identifies evidence coverage gaps that can explain incomplete answers | It is not a direct measure of generated-answer correctness |

**Model recommendations for new runs:** use Gemma 4 31B for Assignment 2 and Gemma-based evaluation. For Assignment 3, select Qwen3.8-27B or Qwen3.8-Flash-Next-NVFP4 according to the use case. Check the current Lehmus AI catalogue for the corresponding API model IDs before configuring a run. The recorded evaluation predates these recommendations; its scores are historical and have not been regenerated with the replacement models. These evaluation models are distinct from the system-under-test models (Titan Text Embeddings v2 and Amazon Nova Lite v1:0).

**Metrics/approaches not selected:** Answer Semantic Similarity alone would compare answer meaning with a reference but would not identify whether the response is grounded in the retrieved contexts or whether retrieval itself is useful; the selected suite covers those separate dimensions. A separate reference-based answer-correctness score could be added in a follow-up, but was not part of this bounded metric set. Specialized NLI/aspect metrics were not used because no independent aspect rubric was defined. RAGAS synthetic generation was not used for the final test set: the assignment calls for deciding what applies, and the final manually filtered paper-based set is less directly coupled to the system’s own generated answers.

## 4. Implemented system checks

- 130 saved chat completions were checked for HTTP status and retrieved-context count.
- Source coverage was estimated by matching reviewed paper titles to source names in contexts with normalized token overlap (at least 60% of source-name tokens matched). This is an approximate black-box proxy, not internal index inspection.
- `data/system_test_results.json` records bounded repeated chat/context route probes and a malformed context payload. The saved repeated probes have `null` uncached latency because matching requests were served from the local response cache; they therefore **do not establish independent live repeat latency**. The malformed payload returned HTTP 400.
- The client enforces a request budget, caches endpoint calls, and backs off on HTTP 429/502 responses. Report generation reads local saved files and makes no network requests.

## 5. Results and interpretation

### Endpoint and retrieval

- **130/130** saved chat responses returned HTTP 200; all returned **5 contexts**.
- Among **27 uncached** successful responses, median latency was **1.022 s**, p95 **1.248 s**, and maximum **2.226 s**. This is a small observed sample, not a service-level guarantee.
- The expected paper title was found in the top five contexts for **75/75 (100%)** retained named-paper questions and at rank one for **71/75 (94.7%, reported as 95%)**. Title matching is approximate and should not be read as a semantic relevance judgment.
- A conservative answer-text detector flagged **20/75** named-paper answers and **18/28** challenge answers as declines. It is a heuristic and may produce false positives/negatives.
- Example: `q005` asks for a detail from the R-WoM paper. Its expected paper is found in the top five, but the answer is “I don't know,” suggesting answer synthesis/decline behavior can fail even when source recall succeeds.
- The “List every paper” coverage prompt returned a **2,079-character** response rather than a concise, verifiable complete index. A malformed retrieval payload returned HTTP 400. False-premise handling includes cases that explicitly challenge the premise; ambiguous-question handling was inconsistent, including a generic decline instead of a clarifying question.

### RAGAS (102 reference-based questions)

| Metric | Mean | Reading for this evaluation |
|---|---:|---|
| Faithfulness | **0.853** | Strongest of the four; judged claims were generally supported by returned contexts, but this does not prove correctness or completeness. |
| Answer Relevancy | **0.731** | Moderate alignment signal; answers do not always address the question as directly as desired. |
| Context Precision | **0.591** | Lowest mean; retrieved-context relevance/ranking is a clear improvement area. |
| Context Recall | **0.672** | Retrieved contexts do not consistently cover all information represented in references. |

The means are descriptive, depend on the judge/reference quality, and should not be compared to a universal threshold. The report presents them with these caveats rather than as an objective grade.

## 6. Limitations and follow-up

- No human assessment, production usage logs, or internal index/retrieval measurements were available.
- The test set is bounded and intentionally mixed, but does not cover every document or likely user query. Only reference-based questions contribute to RAGAS means.
- Title-token overlap and the decline phrase detector are approximations; both can misclassify.
- Judge and reference quality influence RAGAS scores. Scores do not measure latency, UI usability, or end-user satisfaction.
- Cached repeated probes must not be presented as fresh load/latency tests. A follow-up should use a few bounded, explicitly uncached probes only if authorized and within the assignment request budget.

**Prioritized recommendations:** reduce unsupported declines while exposing citations/evidence; answer collection-wide questions through an authoritative document index; add regression tests for ambiguity, false premises, and safety; and collect bounded uncached per-route latency, retrieval-rank, empty-result, and 429/502 recovery measurements before launch.

## 7. Evaluator artifact map and reproduction

| Artifact | Purpose |
|---|---|
| `report/Evaluation-report-completed.docx` | Concise findings in the assignment’s required three sections |
| `README.md` | Setup, commands, and navigation |
| `src/` | Evaluation, analysis, report-generation, and packaging code |
| `data/testset_final.csv` | Complete final 130-question set |
| `data/raw_responses.jsonl` | Endpoint responses; no endpoint call needed to inspect results |
| `data/ragas_results.csv`, `data/ragas_cache.jsonl` | Per-question RAGAS output and cache |
| `data/system_test_results.json` | Bounded system-check results, including the cached-repeat caveat |
| `LiteratureExplorer-evaluation.zip` | Whitelisted submission archive |

From the repository root, install `requirements.txt`; run `python src/evaluate_ragas.py --judge large` to reproduce missing RAGAS values using saved endpoint data and the judge cache, `python src/create_report.py` to regenerate the report without network calls, and `python src/package_submission.py` to rebuild the archive. Fresh endpoint or judge requests require credentials in a local `.env`; do not commit or package that file.

## 8. Documentation and submission change log

- **Initial plan (retrospectively recorded):** separate RAGAS output evaluation from black-box system checks; create a manually filtered question set; cache endpoint and judge outputs; interpret results with known limitations.
- **Gap review:** confirmed the existing 130-row set, raw responses, 102-row RAGAS output, report, and ZIP. Identified that the report listed means without enough metric-by-metric interpretation, the repeat probes were cache-served, ambiguity was overstated as clarification, and report regeneration lacked a declared `python-docx` dependency.
- **Submission update:** revised `src/create_report.py` so report counts/means come from saved data and it documents the cached-repeat limitation, concrete q005/h012/h017/h028 examples, metric interpretations, and limitations; added this plan; updated `README.md`; declared `python-docx`; and added a safe, explicit ZIP builder. The package excludes `.env`, `assignment-2.md` (which contains supplied credentials), virtual environments, and source PDFs.
- **Validation:** recomputed title-based retrieval rates and RAGAS means from saved artifacts; regenerated the DOCX and ZIP; checked the archive inventory and syntax. No external API requests are needed for these documentation/package steps.
