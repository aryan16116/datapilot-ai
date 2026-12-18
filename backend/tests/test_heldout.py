from evaluation.benchmark import (
    dry_run_provider,
    gold_rows,
    load_dataset,
    run_cases,
    summarize,
)
from evaluation.cases import CASES
from evaluation.heldout import HELDOUT_CASES


def test_heldout_set_has_twelve_new_unique_questions() -> None:
    questions = [case["question"] for case in HELDOUT_CASES]

    assert len(HELDOUT_CASES) == 12
    assert len(set(questions)) == 12
    assert not set(questions) & {case["question"] for case in CASES}
    assert not {case["id"] for case in HELDOUT_CASES} & {case["id"] for case in CASES}


def test_heldout_gold_plans_are_valid_and_return_rows() -> None:
    df = load_dataset()
    for case in HELDOUT_CASES:
        if case["expect"] == "answer":
            assert gold_rows(df, case), case["id"]


def test_dry_run_scores_the_heldout_set_perfectly() -> None:
    records = run_cases(HELDOUT_CASES, load_dataset(), dry_run_provider(HELDOUT_CASES))

    summary = summarize(records)

    assert summary["answerable"]["correct"] == summary["answerable"]["total"] == 9
    assert summary["should_refuse"]["answered_anyway"] == 0