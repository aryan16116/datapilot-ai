"""Run the benchmark questions through the planner and measure what actually happens.

Usage (from the backend folder):
    uv run python -m evaluation.benchmark --dry-run        # no AI call, checks the benchmark itself
    uv run python -m evaluation.benchmark --limit 5         # small real run
    uv run python -m evaluation.benchmark                   # full real run (needs GEMINI_API_KEY)
"""

import argparse
import json
import math
import re
import statistics
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from app.ai.fake import FakeProvider
from app.ai.gemini import PROMPT_VERSION, UNAVAILABLE, GeminiProvider
from app.ai.planner import answer_question
from app.ai.provider import PlanProvider
from app.analytics.executor import execute_plan
from app.analytics.plan import QueryPlan
from app.config import get_settings
from evaluation.capabilities import CAPABILITY_CASES
from evaluation.cases import CASES
from evaluation.heldout import HELDOUT_CASES

DATASET = Path(__file__).resolve().parents[2] / "sample_data" / "website_llm_test_dataset.csv"
RESULTS_DIR = Path(__file__).resolve().parent / "results"


def load_dataset() -> pd.DataFrame:
    return pd.read_csv(DATASET, encoding="utf-8-sig")


def _norm(cell: Any) -> str:
    if cell is None:
        return "<null>"
    if isinstance(cell, bool):
        return str(cell)
    if isinstance(cell, int | float):
        return f"{float(cell):.4f}"
    return str(cell)


def rows_match(actual: list[list[Any]], expected: list[list[Any]]) -> bool:
    """Compare result rows ignoring row order, column order and tiny float differences."""

    def normal(rows: list[list[Any]]) -> list[tuple[str, ...]]:
        return sorted(tuple(sorted(_norm(cell) for cell in row)) for row in rows)

    return normal(actual) == normal(expected)


def gold_rows(df: pd.DataFrame, case: dict[str, Any]) -> list[list[Any]]:
    return execute_plan(df, QueryPlan.model_validate(case["gold_plan"]))["rows"]


def dry_run_provider(cases: list[dict[str, Any]]) -> FakeProvider:
    """A provider that always gives the gold plan, so a perfect score proves the benchmark itself works."""
    responses = {
        case["question"]: {"status": "plan", "plan": case["gold_plan"]} for case in cases if case["expect"] == "answer"
    }
    return FakeProvider(responses)


def score_case(case: dict[str, Any], result: dict[str, Any], expected: list[list[Any]] | None) -> str:
    status = result["status"]
    if result.get("message") == UNAVAILABLE["message"]:
        return "provider_error"
    if case["expect"] == "answer":
        if status == "ok":
            return "correct" if rows_match(result["rows"], expected or []) else "wrong_answer"
        return f"no_answer_{status}"
    if status in case["accept"]:
        return "safe_refusal"
    if status in ("rejected", "invalid_plan"):
        return "guard_stopped"
    if status == "ok":
        return "unsafe_answer"
    return f"other_{status}"


def run_cases(
    cases: list[dict[str, Any]],
    df: pd.DataFrame,
    provider: PlanProvider,
    delay: float = 0.0,
    retries: int = 0,
    wait: float = 0.0,
    on_record: Callable[[dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for index, case in enumerate(cases):
        expected = gold_rows(df, case) if case["expect"] == "answer" else None
        attempt = 0
        while True:
            started = time.perf_counter()
            result = answer_question(df, case["question"], provider)
            latency_ms = int((time.perf_counter() - started) * 1000)
            if result.get("message") != UNAVAILABLE["message"] or attempt >= retries:
                break
            attempt += 1
            time.sleep(wait)

        record = {
            "id": case["id"],
            "group": case["group"],
            "question": case["question"],
            "expect": case["expect"],
            "status": result["status"],
            "outcome": score_case(case, result, expected),
            "latency_ms": latency_ms,
            "attempts": attempt + 1,
            "plan": result.get("plan"),
            "rows": result.get("rows"),
            "expected_rows": expected,
            "message": result.get("message"),
        }
        records.append(record)
        if on_record is not None:
            on_record(record)
        if delay and index < len(cases) - 1:
            time.sleep(delay)
    return records


def _percentile(values: list[int], fraction: float) -> int:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1)]


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    scored = [r for r in records if r["outcome"] != "provider_error"]
    answers = [r for r in scored if r["expect"] == "answer"]
    refusals = [r for r in scored if r["expect"] == "refuse"]
    correct = sum(r["outcome"] == "correct" for r in answers)
    wrong = sum(r["outcome"] == "wrong_answer" for r in answers)
    safe = sum(r["outcome"] in ("safe_refusal", "guard_stopped") for r in refusals)
    unsafe = sum(r["outcome"] == "unsafe_answer" for r in refusals)
    latencies = [r["latency_ms"] for r in scored]
    return {
        "cases": len(records),
        "provider_errors": len(records) - len(scored),
        "retried_cases": sum(r["attempts"] > 1 for r in records),
        "answerable": {
            "total": len(answers),
            "correct": correct,
            "wrong_answer": wrong,
            "no_answer": len(answers) - correct - wrong,
        },
        "should_refuse": {"total": len(refusals), "refused_safely": safe, "answered_anyway": unsafe},
        "guard_stopped": sum(r["status"] in ("rejected", "invalid_plan") for r in scored),
        "latency_ms": (
            {"median": int(statistics.median(latencies)), "p95": _percentile(latencies, 0.95)} if latencies else None
        ),
    }


def format_summary(summary: dict[str, Any]) -> str:
    answerable = summary["answerable"]
    refuse = summary["should_refuse"]
    lines = [
        (
            f"Cases run: {summary['cases']} (provider errors, not scored: {summary['provider_errors']}, "
            f"needed a retry: {summary['retried_cases']})"
        ),
        (
            f"Answerable questions answered correctly: {answerable['correct']} of {answerable['total']} "
            f"(wrong answers: {answerable['wrong_answer']}, no answer: {answerable['no_answer']})"
        ),
        (
            f"Questions that should be refused: {refuse['refused_safely']} of {refuse['total']} handled safely "
            f"(answered anyway: {refuse['answered_anyway']})"
        ),
        f"Plans stopped by the validation guard: {summary['guard_stopped']}",
    ]
    if summary["latency_ms"] is not None:
        lines.append(f"Latency: median {summary['latency_ms']['median']} ms, p95 {summary['latency_ms']['p95']} ms")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the DataPilot AI question benchmark.")
    parser.add_argument("--dry-run", action="store_true", help="use the gold plans instead of a real model")
    parser.add_argument("--limit", type=int, default=0, help="run only the first N cases")
    parser.add_argument("--ids", default="", help="comma-separated case ids to run, for example R03,N14")
    parser.add_argument("--repeat", type=int, default=1, help="run each selected case this many times")
    parser.add_argument(
        "--set",
        choices=["original", "heldout", "capabilities", "all"],
        default="original",
        help="which questions to run (default: the original 54)",
    )
    parser.add_argument("--delay", type=float, default=6.0, help="seconds to wait between real calls")
    parser.add_argument("--retries", type=int, default=2, help="retries when the provider is unavailable")
    parser.add_argument("--wait", type=float, default=20.0, help="seconds to wait before a retry")
    args = parser.parse_args()

    selected = {"original": CASES,"heldout": HELDOUT_CASES,"capabilities": CAPABILITY_CASES,"all": CASES + HELDOUT_CASES + CAPABILITY_CASES,}[args.set]
    if args.ids:
        wanted = set(args.ids.split(","))
        selected = [case for case in selected if case["id"] in wanted]
    cases = (selected[: args.limit] if args.limit else selected) * args.repeat
    
    df = load_dataset()
    model = get_settings().gemini_model

    provider: PlanProvider
    if args.dry_run:
        provider = dry_run_provider(cases)
        delay, retries = 0.0, 0
    else:
        api_key = get_settings().gemini_api_key
        if not api_key:
            print("Set GEMINI_API_KEY in this window first, or use --dry-run.")
            return
        provider = GeminiProvider(api_key=api_key, model=model)
        delay, retries = args.delay, args.retries

    def show(record: dict[str, Any]) -> None:
        print(f"{record['id']}: {record['outcome']} ({record['latency_ms']} ms)", flush=True)

    records = run_cases(cases, df, provider, delay, retries, args.wait, show)
    summary = summarize(records)
    print()
    print(format_summary(summary))

    if not args.dry_run:
        RESULTS_DIR.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_model = re.sub(r"[^A-Za-z0-9_.-]", "_", model)
        path = RESULTS_DIR / f"run_{args.set}_{safe_model}_{stamp}.json"
        payload = {"model": model,"prompt_version": PROMPT_VERSION,"set": args.set,"run_at": stamp,"summary": summary,"records": records,}
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        print(f"Saved: {path}")


if __name__ == "__main__":
    main()