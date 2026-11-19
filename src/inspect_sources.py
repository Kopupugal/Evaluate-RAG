import json
from pathlib import Path

for f in Path("data/cache").glob("*.json"):
    d = json.loads(f.read_text())
    if d["route"] == "/v1/chat/completions":
        print(json.dumps(d["response"].get("sources"), indent=2, ensure_ascii=False))