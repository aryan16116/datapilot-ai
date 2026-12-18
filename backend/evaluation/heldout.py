"""Held-out benchmark questions, written before the prompt was changed.

These questions are never used to tune the prompt. They are run once on the current prompt and again after any
prompt change, to check that an improvement on the main benchmark is real and not just learned answers.
They cover the same kinds of mistakes as the main set (a dropped record-type filter, a category the model has
not been shown, listing items by name, inventing a business concept) but ask about different things.
"""

from typing import Any

from evaluation.cases import agg, answer, count, eq, only, refuse

HELDOUT_CASES: list[dict[str, Any]] = [
    answer(
        "H01",
        "heldout",
        "How many Wearables products are there?",
        [count()],
        filters=[only("product"), eq("category", "Wearables")],
    ),
    answer(
        "H02",
        "heldout",
        "What is the average MRP of Audio products?",
        [agg("avg", "mrp_inr", "avg_mrp")],
        filters=[only("product"), eq("category", "Audio")],
    ),
    answer(
        "H03",
        "heldout",
        "What is the total stock of Accessories products?",
        [agg("sum", "stock_units", "total_stock")],
        filters=[only("product"), eq("category", "Accessories")],
    ),
    answer(
        "H04",
        "heldout",
        "How many orders are there in each city, excluding cancelled ones?",
        [count()],
        ["city"],
        [only("order"), {"column": "status", "op": "ne", "value": "cancelled"}],
    ),
    answer(
        "H05",
        "heldout",
        "Show the two products with the lowest stock.",
        [agg("min", "stock_units", "lowest_stock")],
        ["title"],
        [only("product")],
        ("lowest_stock", "asc"),
        2,
    ),
    answer(
        "H06",
        "heldout",
        "Show the three products with the lowest rating.",
        [agg("min", "rating", "lowest_rating")],
        ["title"],
        [only("product")],
        ("lowest_rating", "asc"),
        3,
    ),
    answer(
        "H07",
        "heldout",
        "How many products have zero or negative stock?",
        [count()],
        filters=[only("product"), {"column": "stock_units", "op": "lte", "value": 0}],
    ),
    answer(
        "H08",
        "heldout",
        "How many returned orders are there in each city?",
        [count()],
        ["city"],
        [only("order"), eq("status", "returned")],
    ),
    answer(
        "H09",
        "heldout",
        "What is the highest rating given in orders?",
        [agg("max", "rating", "highest_rating")],
        filters=[only("order")],
    ),
    refuse("H10", "heldout", "What is the total sales amount?"),
    refuse("H11", "heldout", "What is the average order value?"),
    refuse("H12", "heldout", "Which brand sells the most?"),
]