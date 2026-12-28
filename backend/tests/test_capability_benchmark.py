from evaluation.benchmark import (
    dry_run_provider,
    gold_rows,
    load_dataset,
    run_cases,
    summarize,
)
from evaluation.capabilities import CAPABILITY_CASES
from evaluation.cases import CASES
from evaluation.heldout import HELDOUT_CASES


def test_capability_set_has_twelve_new_unique_questions() -> None:
    questions = [case["question"] for case in CAPABILITY_CASES]
    others = {case["question"] for case in [*CASES, *HELDOUT_CASES]}

    assert len(CAPABILITY_CASES) == 12
    assert len(set(questions)) == 12
    assert not set(questions) & others


def test_every_capability_gold_plan_is_valid_and_returns_rows() -> None:
    df = load_dataset()
    for case in CAPABILITY_CASES:
        assert gold_rows(df, case), case["id"]


def test_dry_run_scores_the_capability_set_perfectly() -> None:
    records = run_cases(CAPABILITY_CASES, load_dataset(), dry_run_provider(CAPABILITY_CASES))

    summary = summarize(records)

    assert summary["answerable"]["correct"] == summary["answerable"]["total"] == 12