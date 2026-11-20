import re
import time
from pathlib import Path
import pandas as pd
import requests

out = Path("data/papers")
out.mkdir(parents=True, exist_ok=True)
sample = pd.read_csv("data/sampled_docs.csv")

HEADERS = {"User-Agent": "Mozilla/5.0 (course assignment; personal use)"}
status, seen = [], {}

for _, r in sample.iterrows():
    num = int(r["Num"])
    seen[num] = seen.get(num, 0) + 1
    name = f"{num:03d}" + ("" if seen[num] == 1 else f"_{seen[num]}") + ".pdf"
    url = str(r["URL"])
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,6})", url)
    if not m:
        status.append((num, r["Title"], url, "MANUAL (not arXiv)", name))
        continue
    pdf_url = f"https://arxiv.org/pdf/{m.group(1)}"
    dest = out / name
    if dest.exists():
        status.append((num, r["Title"], url, "already downloaded", name))
        continue
    try:
        resp = requests.get(pdf_url, headers=HEADERS, timeout=60)
        if resp.status_code == 200 and resp.content[:4] == b"%PDF":
            dest.write_bytes(resp.content)
            status.append((num, r["Title"], url, "OK", name))
        else:
            status.append((num, r["Title"], url, f"FAILED http {resp.status_code}", name))
    except requests.RequestException as e:
        status.append((num, r["Title"], url, f"FAILED {type(e).__name__}", name))
    time.sleep(3)  # be polite to arXiv

df = pd.DataFrame(status, columns=["Num", "Title", "URL", "status", "file"])
df.to_csv("data/papers_status.csv", index=False)
print(df[["Num", "status", "Title"]].to_string(index=False))
print()
print(df["status"].value_counts().to_string())