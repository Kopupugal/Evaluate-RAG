import json
from pathlib import Path
import pymupdf as fitz
import pandas as pd

status = pd.read_csv("data/papers_status.csv")
out = Path("data/text")
out.mkdir(parents=True, exist_ok=True)

rows = []
for _, r in status.iterrows():
    pdf = Path("data/papers") / r["file"]
    if not pdf.exists():
        continue
    target = out / f"{pdf.stem}.json"
    if target.exists():
        print("already extracted:", pdf.name)
        continue
    try:
        doc = fitz.open(str(pdf))
        pages = [{"page": i + 1, "text": page.get_text()} for i, page in enumerate(doc)]
        doc.close()
    except Exception as e:
        print("FAILED", pdf.name, type(e).__name__)
        continue
    chars = sum(len(p["text"]) for p in pages)
    target.write_text(json.dumps(
        {"num": int(r["Num"]), "title": r["Title"], "url": r["URL"],
         "file": r["file"], "pages": pages}, ensure_ascii=False))
    print(f"{pdf.name}: {len(pages)} pages, {chars} chars | {str(r['Title'])[:50]}", flush=True)
    rows.append((pdf.name, len(pages), chars))

print("\nextracted this run:", len(rows))
small = [x for x in rows if x[2] < 5000]
print("suspicious (under 5000 chars, maybe scanned or broken):", small)