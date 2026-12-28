"""Benchmark questions for the newer plan features: missing counts, median, shares, calculations and text search.

Written before the prompt learned about these features, and kept separate from the earlier sets so that
results for new features are reported on their own.
"""

from typing import Any

from evaluation.cases import agg, answer, count, only

CAPABILITY_CASES: list[dict[str, Any]] = [
    answer(
        "K01",
        "capabilities",
        "How many orders have no city recorded?",
        [agg("count_missing", "city", "missing_city")],
        filters=[only("order")],
    ),
    answer(
        "K02",
        "capabilities",
        "How many products are missing an MRP?",
        [agg("count_missing", "mrp_inr", "missing_mrp")],
        filters=[only("product")],
    ),
    answer(
        "K03",
        "capabilities",
        "What is the median rating of products?",
        [agg("median", "rating", "median_rating")],
        filters=[only("product")],
    ),
    answer(
        "K04",
        "capabilities",
        "What is the median MRP of products?",
        [agg("median", "mrp_inr", "median_mrp")],
        filters=[only("product")],
    ),
    answer(
        "K05",
        "capabilities",
        "What share of all records does each record type make up?",
        [{"agg": "count", "share": True, "alias": "share"}],
        ["record_type"],
    ),
    answer(
        "K06",
        "capabilities",
        "What share of orders does each status have?",
        [{"agg": "count", "share": True, "alias": "share"}],
        ["status"],
        [only("order")],
    ),
    answer(
        "K07",
        "capabilities",
        "What is the total inventory value, MRP times stock, for each product category?",
        [
            {
                "agg": "sum",
                "column": "mrp_inr",
                "arithmetic": "multiply",
                "other_column": "stock_units",
                "alias": "inventory_value",
            }
        ],
        ["category"],
        [only("product")],
    ),
    answer(
        "K08",
        "capabilities",
        "How many records mention refund in the title?",
        [count()],
        filters=[{"column": "title", "op": "contains", "value": "refund"}],
    ),
    answer(
        "K09",
        "capabilities",
        "How many FAQ or policy records mention return in the answer?",
        [count()],
        filters=[only("faq_policy"), {"column": "answer", "op": "contains", "value": "return"}],
    ),
    answer(
        "K10",
        "capabilities",
        "What is the median rating given in orders?",
        [agg("median", "rating", "median_rating")],
        filters=[only("order")],
    ),
    answer(
        "K11",
        "capabilities",
        "How many records are missing a rating?",
        [agg("count_missing", "rating", "missing_rating")],
    ),
    answer(
        "K12",
        "capabilities",
        "What share of products does each category hold?",
        [{"agg": "count", "share": True, "alias": "share"}],
        ["category"],
        [only("product")],
    ),
]