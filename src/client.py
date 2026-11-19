import os, json, time, hashlib
from pathlib import Path
import requests
from dotenv import load_dotenv

load_dotenv()

BASE = os.environ["ENDPOINT_BASE_URL"].rstrip("/")
KEY = os.environ["ENDPOINT_API_KEY"]
CACHE = Path("data/cache")
CACHE.mkdir(parents=True, exist_ok=True)
COUNTER = Path("data/request_count.json")
BUDGET = 950  # stay under ~1000 including dev/testing


def _count():
    return json.loads(COUNTER.read_text())["n"] if COUNTER.exists() else 0


def _bump():
    COUNTER.write_text(json.dumps({"n": _count() + 1}))


def call(route, payload, use_cache=True, max_retries=3, timeout=60):
    """route: '/v1/chat/completions' or '/v1/context'.
    Returns a dict with response, status, latency_s, cached."""
    key = hashlib.sha256((route + json.dumps(payload, sort_keys=True)).encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if use_cache and f.exists():
        return {**json.loads(f.read_text()), "cached": True}

    result = None
    for attempt in range(max_retries + 1):
        if _count() >= BUDGET:
            raise RuntimeError("Request budget reached")
        _bump()
        t0 = time.perf_counter()
        try:
            r = requests.post(
                BASE + route,
                json=payload,
                timeout=timeout,
                headers={
                    "Authorization": f"Bearer {KEY}",
                    "Content-Type": "application/json",
                },
            )
        except requests.RequestException as e:
            result = {
                "route": route,
                "payload": payload,
                "status": None,
                "error": str(e),
                "latency_s": time.perf_counter() - t0,
            }
            break
        latency = time.perf_counter() - t0
        if r.status_code in (429, 502) and attempt < max_retries:
            time.sleep(5 * (attempt + 1))
            continue
        try:
            body = r.json()
        except ValueError:
            body = r.text
        result = {
            "route": route,
            "payload": payload,
            "status": r.status_code,
            "response": body,
            "latency_s": latency,
        }
        break

    if result.get("status") not in (401, 403):
        f.write_text(json.dumps(result, ensure_ascii=False))
    return {**result, "cached": False}