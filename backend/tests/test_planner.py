import pandas as pd

from app.ai.fake import FakeProvider
from app.ai.planner import answer_question

DF = pd.DataFrame(
    {
        "product": ["Pen", "Pen", "Book", "Book", "Cap"],
        "price": [10.0, 20.0, 50.0, 30.0, 5.0],
        "quantity": [1, 2, 1, 3, 4],
    }
)

TOTAL_PRICE_PLAN = {
    "status": "plan",
    "plan": {
        "group_by": ["product"],
        "measures": [{"agg": "sum", "column": "price", "alias": "total"}],
        "order_by": {"field": "total", "direction": "desc"},
    },
}


def test_valid_plan_is_executed() -> None:
    provider = FakeProvider({"total price per product": TOTAL_PRICE_PLAN})

    result = answer_question(DF, "total price per product", provider)

    assert result["status"] == "ok"
    assert result["rows"] == [["Book", 80.0], ["Pen", 30.0], ["Cap", 5.0]]


def test_plan_with_unknown_column_is_rejected() -> None:
    bad = {
        "status": "plan",
        "plan": {"group_by": ["profit_margin"], "measures": [{"agg": "count", "alias": "n"}]},
    }

    result = answer_question(DF, "show profit", FakeProvider({"show profit": bad}))

    assert result["status"] == "rejected"


def test_reply_with_extra_sql_field_is_invalid() -> None:
    sneaky = {**TOTAL_PRICE_PLAN, "sql": "DROP TABLE users"}

    result = answer_question(DF, "q", FakeProvider({"q": sneaky}))

    assert result["status"] == "invalid_plan"


def test_garbage_reply_is_invalid() -> None:
    result = answer_question(DF, "q", FakeProvider({"q": {"hello": "world"}}))

    assert result["status"] == "invalid_plan"


def test_unsupported_question_is_passed_through() -> None:
    result = answer_question(DF, "what is the weather?", FakeProvider())

    assert result["status"] == "unsupported"
    assert result["message"]


def test_only_schema_is_sent_to_the_provider() -> None:
    provider = FakeProvider()

    answer_question(DF, "anything", provider, include_value_hints=False)

    _question, schema = provider.calls[0]
    assert schema == {"product": "categorical", "price": "numeric", "quantity": "numeric"}
    assert "Pen" not in str(provider.calls)
    
def test_low_cardinality_values_are_sent_as_hints() -> None:
    provider = FakeProvider()

    answer_question(DF, "anything", provider)

    assert provider.hints[0] == {"product": ["Pen", "Book", "Cap"]}


def test_high_cardinality_columns_are_not_sent_as_hints() -> None:
    df = pd.DataFrame({"name": [f"person {i}" for i in range(50)]})
    provider = FakeProvider()

    answer_question(df, "anything", provider)

    assert provider.hints[0] == {}  