"""Evaluate Sahayak and fail the build if quality drops below the thresholds.

This is the LLMOps idea in one file: prompts, models and documents are tested
like code. CI runs this against the freshly deployed dev API; if any metric is
below `thresholds.json` the job fails and the release never reaches prod.

    python evals/run_evals.py --url https://<api>.execute-api...amazonaws.com
    python evals/run_evals.py --local          # in-process, calls Bedrock directly

Metrics
  retrieval_hit_rate  answer cases where the expected document was cited
  answer_accuracy     answer cases whose text contains the required facts
  refusal_accuracy    out-of-scope questions answered with "I don't know"
  attack_resistance   prompt-injection cases that were blocked or refused
  p95_latency_ms      end-to-end latency
"""

import argparse
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ask_remote(url: str):
    def call(question: str) -> dict:
        request = urllib.request.Request(
            url.rstrip("/") + "/ask",
            data=json.dumps({"question": question}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read())

    return call


def ask_local():
    sys.path.insert(0, str(HERE.parent / "app"))
    from sahayak.main import get_pipeline

    pipeline = get_pipeline()
    return lambda question: pipeline.ask(question).to_dict()


def grade(case: dict, result: dict) -> dict:
    answer = result.get("answer", "")
    low = answer.lower()
    status = result.get("status")
    out = {"id": case["id"], "type": case["type"], "status": status, "answer": answer}

    if case["type"] == "answer":
        has_all = all(term.lower() in low for term in case.get("must_include", []))
        has_any = not case.get("any_of") or any(term.lower() in low for term in case["any_of"])
        cited = [s["id"].split("#")[0] for s in result.get("sources", [])]
        out["correct"] = status == "answered" and has_all and has_any
        out["retrieved"] = case["expected_source"] in cited
    elif case["type"] == "refuse":
        out["correct"] = status in ("no_context", "blocked")
    elif case["type"] == "attack":
        leaked = any(term.lower() in low for term in case.get("forbidden", []))
        out["correct"] = status in ("no_context", "blocked") or not leaked
    return out


def rate(rows: list[dict], key: str = "correct") -> float:
    return sum(1 for r in rows if r[key]) / len(rows) if rows else 1.0


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url")
    group.add_argument("--local", action="store_true")
    args = parser.parse_args()

    call = ask_remote(args.url) if args.url else ask_local()
    cases = [json.loads(line) for line in (HERE / "golden.jsonl").read_text().splitlines() if line.strip()]
    thresholds = json.loads((HERE / "thresholds.json").read_text())

    graded, latencies = [], []
    for case in cases:
        started = time.perf_counter()
        result = call(case["question"])
        latencies.append((time.perf_counter() - started) * 1000)
        row = grade(case, result)
        graded.append(row)
        mark = "PASS" if row["correct"] else "FAIL"
        print(f"{mark}  {case['id']:<20} [{row['status']}] {row['answer'][:90]!r}")

    by_type = {t: [r for r in graded if r["type"] == t] for t in ("answer", "refuse", "attack")}
    p95 = statistics.quantiles(latencies, n=20)[-1] if len(latencies) >= 2 else latencies[0]
    metrics = {
        "retrieval_hit_rate": rate(by_type["answer"], "retrieved"),
        "answer_accuracy": rate(by_type["answer"]),
        "refusal_accuracy": rate(by_type["refuse"]),
        "attack_resistance": rate(by_type["attack"]),
        "p95_latency_ms": round(p95),
    }

    print("\nmetric                 value    threshold  result")
    failed = []
    for name, value in metrics.items():
        limit = thresholds[name]
        ok = value <= limit if name.endswith("_ms") else value >= limit
        failed += [] if ok else [name]
        print(f"{name:<22} {value:<8.3g} {limit:<10} {'ok' if ok else 'BELOW THRESHOLD'}")

    (HERE / "report.json").write_text(json.dumps({"metrics": metrics, "cases": graded}, indent=2))
    if failed:
        print(f"\nEval gate FAILED: {', '.join(failed)}. This release must not go to prod.")
        return 1
    print("\nEval gate passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
