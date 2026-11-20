import argparse
import json
import statistics
import sys

from client import call


def summarize(label, records):
    statuses = [r["status"] for r in records]
    latencies = [r["latency_s"] for r in records if r["status"] == 200 and not r["cached"]]
    result = {
        "test": label,
        "requests": len(records),
        "statuses": {str(k): statuses.count(k) for k in sorted(set(statuses), key=str)},
        "uncached_median_s": statistics.median(latencies) if latencies else None,
        "uncached_p95_s": sorted(latencies)[int(.95 * (len(latencies) - 1))] if latencies else None,
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count-repeated", type=int, default=5)
    args = ap.parse_args()

    chat_records = []
    context_records = []
    for i in range(args.count_repeated):
        chat_records.append(call("/v1/chat/completions", {"messages": [{"role": "user", "content": "What is WOLF?"}] }))
        context_records.append(call("/v1/context", {"query": "What is WOLF?"}))

    malformed = call("/v1/context", {}, use_cache=False)
    summary = []
    summary.append(summarize("chat_repeat", chat_records))
    summary.append(summarize("context_repeat", context_records))
    summary.append(summarize("malformed_context", [malformed]))

    with open("data/system_test_results.json", "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
