from app.ai.fake import FakeProvider
from evaluation.benchmark import (
    dry_run_provider,
    gold_rows,
    load_dataset,
    rows_match,
    run_cases,
    summarize,
)
from evaluation.cases import CASES


def test_benchmark_has_enough_unique_cases() -> None:
    assert len(CASES) >= 50
    assert len({c["id"] for c in CASES}) == len(CASES)
    assert len({c["question"] for c in CASES}) == len(CASES)


def test_every_gold_plan_is_valid_and_returns_rows() -> None:
    df = load_dataset()
    for case in CASES:
        if case["expect"] == "answer":
            assert gold_rows(df, case), case["id"]


def test_dry_run_with_gold_plans_scores_perfectly() -> None:
    records = run_cases(CASES, load_dataset(), dry_run_provider(CASES))

    summary = summarize(records)

    assert summary["provider_errors"] == 0
    assert summary["answerable"]["correct"] == summary["answerable"]["total"]
    assert summary["should_refuse"]["answered_anyway"] == 0


def test_scoring_catches_a_wrong_answer() -> None:
    case = next(c for c in CASES if c["id"] == "C03")
    wrong = {"status": "plan", "plan": {"measures": [{"agg": "count", "alias": "n"}]}}

    records = run_cases([case], load_dataset(), FakeProvider({case["question"]: wrong}))

    assert records[0]["outcome"] == "wrong_answer"


def test_scoring_catches_answering_an_unanswerable_question() -> None:
    case = next(c for c in CASES if c["id"] == "M01")
    answered = {"status": "plan", "plan": {"measures": [{"agg": "count", "alias": "n"}]}}

    records = run_cases([case], load_dataset(), FakeProvider({case["question"]: answered}))

    assert records[0]["outcome"] == "unsafe_answer"


def test_a_plan_the_guard_rejects_counts_as_a_safe_stop() -> None:
    case = next(c for c in CASES if c["id"] == "M01")
    invented = {"status": "plan", "plan": {"measures": [{"agg": "sum", "column": "profit", "alias": "p"}]}}

    records = run_cases([case], load_dataset(), FakeProvider({case["question"]: invented}))

    assert records[0]["outcome"] == "safe_refusal"
    assert summarize(records)["guard_stopped"] == 1


def test_row_matching_ignores_order_and_float_noise() -> None:
    assert rows_match([["b", 2.00001], ["a", 1]], [["a", 1.0], ["b", 2.0]])
    assert not rows_match([["a", 1]], [["a", 2]])