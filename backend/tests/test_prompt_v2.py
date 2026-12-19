import pandas as pd

from app.ai.fake import FakeProvider
from app.ai.gemini import PROMPT_VERSION, build_prompt
from app.ai.planner import answer_question


def test_columns_with_up_to_twenty_values_are_sent_as_hints() -> None:
    df = pd.DataFrame({"category": [f"c{i}" for i in range(17)] * 2, "n": range(34)})
    provider = FakeProvider()

    answer_question(df, "anything", provider)

    assert provider.hints[0] is not None
    assert len(provider.hints[0]["category"]) == 17


def test_columns_with_more_than_twenty_values_are_not_sent_as_hints() -> None:
    df = pd.DataFrame({"category": [f"c{i}" for i in range(21)] * 2})
    provider = FakeProvider()

    answer_question(df, "anything", provider)

    assert provider.hints[0] == {}


def test_prompt_carries_the_listing_and_missing_concept_rules() -> None:
    prompt = build_prompt("q", {"a": "categorical"})

    assert "group by the column that names the items" in prompt
    assert "clearly means that concept" in prompt


def test_prompt_version_is_recorded() -> None:
    assert PROMPT_VERSION == "v2"