import json
from pathlib import Path

for f in Path("data/cache").glob("*.json"):
    d = json.loads(f.read_text())
    resp = d.get("response", {})
    ctxs = resp.get("contexts", []) if isinstance(resp, dict) else []
    print(d["route"], "status", d["status"], "latency", round(d["latency_s"], 2))
    print("  number of chunks:", len(ctxs))
    for c in ctxs:
        print("   ", c.get("source"), "p.", c.get("page"), "score", round(c.get("score", 0), 3), "chars", len(c.get("text", "")))
    print("  top-level keys:", list(resp.keys()) if isinstance(resp, dict) else type(resp))