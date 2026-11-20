import json, statistics
from pathlib import Path
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
recs = [json.loads(l) for l in (ROOT/'data/raw_responses.jsonl').read_text().splitlines() if l.strip()]
raw = pd.DataFrame(recs)
lat = [r['latency_s'] for r in recs if r['status']==200 and not r['cached']]
median_lat = statistics.median(lat) if lat else None
p95_lat = sorted(lat)[int(.95*(len(lat)-1))] if lat else None
max_lat = max(lat) if lat else None

ragas_path = ROOT/'data/ragas_results.csv'
ragas_text = 'Ragas results are pending completion.'
if ragas_path.exists():
    df = pd.read_csv(ragas_path)
    metrics=['faithfulness','answer_relevancy','context_precision','context_recall']
    means={m: df[m].mean() for m in metrics if m in df.columns}
    ragas_text='Full Ragas means: ' + ', '.join(f'{k}={v:.3f}' for k,v in means.items()) + f" (n={len(df)})."

doc=Document()
styles=doc.styles
styles['Normal'].font.name='Aptos'
styles['Normal'].font.size=Pt(10)
styles['Title'].font.size=Pt(18)

doc.add_heading('LiteratureExplorer RAG Evaluation',0)
doc.add_paragraph('XYZ Inc. | Individual assessment report')

doc.add_heading('Evaluation approach',1)
doc.add_paragraph(
    'I evaluated 130 external questions: 75 manually retained paper questions, 27 unnamed-paper rewrites, and 28 hard/edge questions. '
    'A separate reference answer and source paper are included for 102 reference-based questions. Raw endpoint responses were cached. '
    'I used Ragas Faithfulness, Answer Relevancy, Context Precision, and Context Recall. Faithfulness and context recall measure whether answers are grounded in and supported by retrieved evidence; '
    'answer relevancy measures whether the response addresses the question; context precision measures whether relevant evidence is ranked/useful. '
    'I excluded Answer Semantic Similarity, NLI-based aspect metrics, and Ragas synthetic test generation for the final end-to-end output score because references and source contexts were already controlled and these questions were designed for answerability, not generated around model answers.'
)
doc.add_paragraph(
    'The large GPT OSS 120B model was used as the main judge, with Gemma4 26B used for trial runs. The Lehmus embedding model was used only by Ragas metrics that need embeddings. '
    'The endpoint itself uses Titan Text Embeddings v2 and Nova Lite v1:0. All endpoint calls were limited to at most two routes in a repeated test, cached, and kept below the request budget.'
)

doc.add_heading('Findings',1)
doc.add_paragraph(
    'Retrieval coverage was strong: the expected source paper appeared in the top five retrieved contexts for 100%% of the 75 retained paper questions and in top one for 95%%. '
    'The endpoint always returned five contexts and 130/130 chat completions returned HTTP 200. Bounded repeat probes also returned 200 for chat and context routes. '
    'For 27 uncached observations, median latency was %.3fs, p95 %.3fs, and maximum %.3fs.' % (median_lat, p95_lat, max_lat)
)
doc.add_paragraph(
    ragas_text + ' A simple decline-text heuristic is not a complete human safety verdict, but it found 20/75 retained paper answers and 18/28 hard questions using the project’s conservative phrase detector. '
    'Out-of-scope and unanswerable groups were handled short and consistently. False-premise questions were also corrected. Ambiguous questions asked for clarification. '
)
doc.add_paragraph(
    'Concrete concerns remain: 27% of the retained paper set were classified as declines despite all expected papers appearing in retrieval, indicating failures in grounding or answer synthesis rather than source recall in that subset. '
    'The collection-wide coverage test was weak: a request to list every paper produced a large 2,079-character narrative instead of a verifiable grounded list. '
    'Malformed context payloads returned HTTP 400; this is useful validation behavior. The 130-answer sample also showed coverage across 109 distinct source files, while 109-source heterogeneity makes both source-name matching and a 5-chunk cutoff worth further study.'
)
doc.add_paragraph(
    'Limitations: no human judgement, no production traffic, and no internal retrieval index measurements were available. Black-box source-title matching is approximate. '
    'Ragas scores depend on judge and reference quality and are not objective end-user quality measures. The 102 reference-based questions do not cover every paper or every interaction mode.'
)

doc.add_heading('Final verdict and areas to improve',1)
doc.add_paragraph(
    'Verdict: the system is promising for source recall and structured paper lookup, but not ready to launch as a fully trusted interface without improvements. '
    'Priority 1: reduce unnecessary declines and add a source-grounding/answer fallback that says which retrieved passage supports or does not support the answer. '
    'Priority 2: improve coverage and the “every paper” response by retrieving an authoritative document index instead of letting the model infer completeness. '
    'Priority 3: add explicit handling for ambiguous, false-premise, and no-information questions, plus regression tests for adversarial/safety prompts. '
    'Priority 4: instrument per-route latency, empty retrieval, retrieval ranking, and 429/502 recovery before UI launch.'
)

doc.save(ROOT/'report/Evaluation-report-completed.docx')
print(ROOT/'report/Evaluation-report-completed.docx')
