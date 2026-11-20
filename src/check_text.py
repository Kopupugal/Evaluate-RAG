import json
from pathlib import Path

rows = []
for f in sorted(Path("data/text").glob("*.json")):
    d = json.loads(f.read_text())
    chars = sum(len(p["text"]) for p in d["pages"])
    rows.append((f.stem, len(d["pages"]), chars, d["title"][:55]))

print("file  pages  chars  title")
for r in rows:
    print(f"{r[0]:<6}{r[1]:<7}{r[2]:<8}{r[3]}")

print()
print("papers extracted:", len(rows))
print("suspicious (under 5000 chars):", [r[0] for r in rows if r[2] < 5000])