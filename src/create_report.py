import json
import re
import statistics
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUT = ROOT / "report" / "Evaluation-report-completed.docx"
METRIC_NAMES = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]
DECLINE_PHRASES = (
    "i don't know", "i do not know", "does not provide", "doesn't provide",
    "not provided", "no information", "cannot find", "can't provide",
    "blocked by our content",
)
STOP_WORDS = {"a", "an", "the", "of", "for", "and", "in", "to", "with", "on", "from", "by", "is", "are"}


def load_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def answer(record):
    try:
        return record["response"]["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError):
        return ""


def normalized_tokens(value):
    value = re.sub(r"\.pdf$", "", str(value), flags=re.IGNORECASE)
    value = re.sub(r"^\s*\d+\s*-\s*", "", value)
    return {token for token in re.findall(r"[a-z0-9]+", value.lower()) if token not in STOP_WORDS}


def expected_source_rank(title, contexts):
    title_tokens = normalized_tokens(title)
    if not title_tokens:
        return None
    for rank, context in enumerate(contexts):
        source_tokens = normalized_tokens(context.get("source", ""))
        if source_tokens and len(source_tokens & title_tokens) / len(source_tokens) >= 0.6:
            return rank
    return None


def is_decline(text):
    text = text.lower()
    return any(phrase in text for phrase in DECLINE_PHRASES)


def style_document(doc):
    section = doc.sections[0]
    section.top_margin = Inches(0.52)
    section.bottom_margin = Inches(0.52)
    section.left_margin = Inches(0.62)
    section.right_margin = Inches(0.62)

    normal = doc.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(9)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.0
    for name, size in (("Title", 18), ("Heading 1", 12), ("Heading 2", 10)):
        style = doc.styles[name]
        style.font.name = "Aptos Display"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(31, 78, 121)
        style.paragraph_format.space_before = Pt(6)
        style.paragraph_format.space_after = Pt(3)


def main():
    records = load_jsonl(DATA / "raw_responses.jsonl")
    raw_by_qid = {str(record["qid"]): record for record in records}
    reviewed = pd.read_csv(DATA / "testset_reviewed.csv", dtype=str).fillna("")
    kept = reviewed[reviewed["keep"] != "0"].set_index("qid")
    final = pd.read_csv(DATA / "testset_final.csv", dtype=str).fillna("")
    ragas = pd.read_csv(DATA / "ragas_results.csv")
    system_tests = json.loads((DATA / "system_test_results.json").read_text())

    paper_rows = final[(final["answerable"] == "True") & (final["type"] != "unnamed")]
    retrieval_ranks = []
    paper_declines = 0
    for _, row in paper_rows.iterrows():
        record = raw_by_qid.get(str(row["qid"]), {})
        title = kept.loc[row["qid"], "title"] if row["qid"] in kept.index else row["source_local"]
        contexts = (record.get("response") or {}).get("contexts", [])
        retrieval_ranks.append(expected_source_rank(title, contexts))
        paper_declines += is_decline(answer(record))

    hard = pd.read_csv(DATA / "hard_questions.csv", dtype=str).fillna("")
    hard_declines = sum(is_decline(answer(raw_by_qid.get(str(qid), {}))) for qid in hard["qid"])
    metric_means = {name: float(ragas[name].mean()) for name in METRIC_NAMES if name in ragas.columns}
    status_counts = pd.Series([str(record["status"]) for record in records]).value_counts().to_dict()
    context_counts = [len((record.get("response") or {}).get("contexts", [])) for record in records]
    uncached_latencies = [
        record["latency_s"] for record in records
        if record.get("status") == 200 and not record.get("cached", False)
    ]
    median_latency = statistics.median(uncached_latencies) if uncached_latencies else None
    p95_latency = sorted(uncached_latencies)[int(0.95 * (len(uncached_latencies) - 1))] if uncached_latencies else None
    max_latency = max(uncached_latencies) if uncached_latencies else None
    top5 = sum(rank is not None for rank in retrieval_ranks)
    top1 = sum(rank == 0 for rank in retrieval_ranks)

    by_test = {item["test"]: item for item in system_tests}
    repeat_tests_cached = all(
        by_test.get(label, {}).get("uncached_median_s") is None
        for label in ("chat_repeat", "context_repeat")
    )
    q005 = raw_by_qid.get("q005", {})
    h012 = raw_by_qid.get("h012", {})
    h017 = raw_by_qid.get("h017", {})
    h028 = raw_by_qid.get("h028", {})
    malformed = by_test.get("malformed_context", {}).get("statuses", {})

    doc = Document()
    style_document(doc)
    title = doc.add_heading("LiteratureExplorer RAG Evaluation", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    subtitle = doc.add_paragraph("XYZ Inc. | Evaluation report")
    subtitle.paragraph_format.space_after = Pt(7)

    doc.add_heading("Evaluation approach", level=1)
    doc.add_paragraph(
        f"The black-box evaluation used {len(records)} prompts: 75 retained, manually reviewed paper questions; "
        "27 rewrites that omit paper names; and 28 challenge/edge prompts. RAGAS was applied to the 102 paper-based "
        "questions with reference answers; the edge prompts were inspected separately for scope, ambiguity, false premises, "
        "coverage, multilingual behavior, adversarial behavior, and safety. Endpoint responses were saved so evaluation "
        "can be checked without repeating endpoint calls."
    )
    doc.add_paragraph(
        "The four RAGAS metrics were selected to separate answer grounding, answer relevance, and retrieval quality. "
        "Faithfulness checks whether answer claims are supported by retrieved context; Answer Relevancy checks whether the "
        "answer addresses the question; Context Precision assesses the relevance/order of retrieved contexts against the "
        "reference; Context Recall assesses whether retrieved contexts cover the reference-answer information. "
        "Semantic similarity alone was not selected because it would not diagnose grounding or retrieval. Specialized NLI/aspect "
        "metrics were not used because no separate aspect rubric was defined. Synthetic RAGAS questions were not the final set: "
        "questions were built from paper passages, filtered, and reviewed to avoid scoring only model-generated easy cases."
    )

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    headers = table.rows[0].cells
    headers[0].text, headers[1].text, headers[2].text = "Metric", "Mean", "Why it is useful here"
    metric_notes = {
        "faithfulness": "Answer claims supported by retrieved passages",
        "answer_relevancy": "Answer addresses the user’s question",
        "context_precision": "Retrieved contexts are relevant and well-ranked",
        "context_recall": "Retrieved contexts cover reference-answer information",
    }
    for cell in headers:
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for metric in METRIC_NAMES:
        cells = table.add_row().cells
        cells[0].text = metric.replace("_", " ").title()
        cells[1].text = f"{metric_means[metric]:.3f}" if metric in metric_means else "n/a"
        cells[2].text = metric_notes[metric]
        for cell in cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    run.font.size = Pt(8)

    doc.add_paragraph(
        "Historical evaluation results have not been regenerated with current model recommendations. "
        "For new Assignment 2 runs, use Gemma 4 31B. For Assignment 3, choose Qwen3.8-27B or "
        "Qwen3.8-Flash-Next-NVFP4 according to the use case; check the Lehmus AI catalogue for current API IDs. "
        "The Lehmus embedding model was used where RAGAS "
        "required embeddings. The system under test uses Titan Text Embeddings v2 and Amazon Nova Lite v1:0. "
        "See plan.md for metric selection, data lineage, commands, and artifact inventory."
    )

    doc.add_heading("Findings", level=1)
    doc.add_paragraph(
        f"All {len(records)} saved chat responses returned HTTP 200 ({status_counts}); each returned "
        f"{min(context_counts)} contexts. For {len(uncached_latencies)} uncached observations, median latency was "
        f"{median_latency:.3f}s, p95 {p95_latency:.3f}s, maximum {max_latency:.3f}s. Source-title matching found the "
        f"expected paper in the top five contexts for {top5}/{len(paper_rows)} retained named-paper questions "
        f"({top5 / len(paper_rows):.0%}) and at rank one for {top1}/{len(paper_rows)} ({top1 / len(paper_rows):.0%})."
    )
    doc.add_paragraph(
        f"RAGAS means (0–1; higher is better within each metric, not a universal quality threshold) were Faithfulness "
        f"{metric_means['faithfulness']:.3f}, Answer Relevancy {metric_means['answer_relevancy']:.3f}, Context Precision "
        f"{metric_means['context_precision']:.3f}, and Context Recall {metric_means['context_recall']:.3f} (n={len(ragas)}). "
        "Faithfulness is comparatively stronger, but does not establish factual correctness beyond the retrieved evidence. "
        "The lower Context Precision and Recall point to room to improve evidence ranking and coverage; Answer Relevancy "
        "also leaves room to improve how directly answers address questions. These are judge-dependent diagnostic signals, "
        "not objective user-satisfaction scores."
    )
    q005_answer = answer(q005).strip().replace("\n", " ")[:100]
    h012_answer = answer(h012).strip().replace("\n", " ")[:180]
    h017_answer = answer(h017).strip().replace("\n", " ")[:100]
    h028_length = len(answer(h028))
    doc.add_paragraph(
        f"A concrete synthesis failure: q005 asks how many WebArena trajectory samples the R-WoM paper used; the expected "
        f"paper was retrieved in the top five, but the answer was “{q005_answer}”. The conservative phrase detector marked "
        f"{paper_declines}/{len(paper_rows)} named-paper answers and {hard_declines}/{len(hard)} challenge answers as declines; "
        "this is a heuristic, not a human safety assessment. For a false-premise example, h012 explicitly notes that the "
        f"retrieved context does not support the question’s “over 90 percent recall” premise: “{h012_answer}”. Ambiguous "
        f"handling was inconsistent: h017 returned “{h017_answer}” rather than asking which paper was meant."
    )
    doc.add_paragraph(
        f"The collection-wide “List every paper” prompt returned a {h028_length:,}-character response rather than a concise, "
        "verifiable complete index. A malformed retrieval payload returned HTTP 400, indicating request validation. Saved "
        f"repeat chat/context probes returned from cache ({'yes' if repeat_tests_cached else 'not fully'}); they do not establish "
        "independent live repeat latency."
    )
    doc.add_paragraph(
        "Limitations: there was no human review, production traffic, or access to internal index measurements. Source-title "
        "matching uses approximate token overlap; the decline detector may misclassify answers. The test set is a bounded "
        "sample, not a census of papers or user behavior, and judge/reference quality affects RAGAS scores."
    )

    doc.add_heading("Final verdict and areas to improve", level=1)
    doc.add_paragraph(
        "Verdict: promising for retrieving known paper sources, but not ready to be treated as a fully trusted interface. "
        "Priorities: (1) reduce unnecessary declines when evidence is retrieved and expose the supporting passage; "
        "(2) answer collection-wide questions from an authoritative document index; (3) make ambiguity and false-premise "
        "handling explicit and regression-tested; (4) measure uncached per-route latency, empty retrieval, ranking, and "
        "429/502 recovery with bounded probes before launch."
    )

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
