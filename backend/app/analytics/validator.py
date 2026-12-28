from app.analytics.plan import Aggregation, Filter, FilterOp, Measure, QueryPlan

ORDERED_KINDS = {"numeric", "datetime"}
RANGE_OPS = {FilterOp.GT, FilterOp.GTE, FilterOp.LT, FilterOp.LTE}
NUMERIC_AGGS = {Aggregation.SUM, Aggregation.AVG, Aggregation.MEDIAN}
ARITHMETIC_AGGS = {Aggregation.SUM, Aggregation.AVG, Aggregation.MIN, Aggregation.MAX, Aggregation.MEDIAN}
SHARE_AGGS = {Aggregation.SUM, Aggregation.COUNT}
MAX_IN_VALUES = 100
MAX_CONTAINS_LENGTH = 100


class PlanValidationError(Exception):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


def _is_number(value: object) -> bool:
    # bool is a subclass of int in Python, so exclude it explicitly.
    return isinstance(value, int | float) and not isinstance(value, bool)


def _check_filter(flt: Filter, schema: dict[str, str], errors: list[str]) -> None:
    kind = schema.get(flt.column)
    if kind is None:
        errors.append(f"Unknown column '{flt.column}' in filter")
        return

    if flt.op == FilterOp.CONTAINS:
        if kind != "categorical":
            errors.append(f"Operator 'contains' needs a text column, but '{flt.column}' is {kind}")
        elif not isinstance(flt.value, str) or not flt.value.strip():
            errors.append(f"Operator 'contains' on '{flt.column}' needs a non-empty text value")
        elif len(flt.value) > MAX_CONTAINS_LENGTH:
            errors.append(f"Operator 'contains' on '{flt.column}' allows at most {MAX_CONTAINS_LENGTH} characters")
        return

    if flt.op in RANGE_OPS and kind not in ORDERED_KINDS:
        errors.append(f"Operator '{flt.op}' cannot be used on {kind} column '{flt.column}'")
        return

    if flt.op == FilterOp.IN:
        if not isinstance(flt.value, list) or not flt.value:
            errors.append(f"Operator 'in' on '{flt.column}' needs a non-empty list")
            return
        if len(flt.value) > MAX_IN_VALUES:
            errors.append(f"Operator 'in' on '{flt.column}' allows at most {MAX_IN_VALUES} values")
            return
        values = flt.value
    else:
        if isinstance(flt.value, list):
            errors.append(f"Operator '{flt.op}' on '{flt.column}' needs a single value")
            return
        values = [flt.value]

    for value in values:
        if kind == "numeric" and not _is_number(value):
            errors.append(f"Column '{flt.column}' is numeric but got {value!r}")
        elif kind == "boolean" and not isinstance(value, bool):
            errors.append(f"Column '{flt.column}' is boolean but got {value!r}")
        elif kind in ("categorical", "datetime") and not isinstance(value, str):
            errors.append(f"Column '{flt.column}' is {kind} but got {value!r}")


def _check_measure(measure: Measure, schema: dict[str, str], group_by: list[str], errors: list[str]) -> None:
    kind: str | None = None
    if measure.column is None:
        if measure.agg != Aggregation.COUNT:
            errors.append(f"Aggregation '{measure.agg}' needs a column")
    else:
        kind = schema.get(measure.column)
        if kind is None:
            errors.append(f"Unknown column '{measure.column}' in measure '{measure.alias}'")
        elif measure.agg in NUMERIC_AGGS and kind != "numeric":
            errors.append(f"'{measure.agg}' needs a numeric column, but '{measure.column}' is {kind}")
        elif measure.agg in (Aggregation.MIN, Aggregation.MAX) and kind not in ORDERED_KINDS:
            errors.append(f"'{measure.agg}' needs a numeric or datetime column, but '{measure.column}' is {kind}")

    if measure.arithmetic is None and measure.other_column is None:
        pass
    elif measure.arithmetic is None or measure.other_column is None:
        errors.append(f"Measure '{measure.alias}' needs both 'arithmetic' and 'other_column', or neither")
    else:
        if measure.agg not in ARITHMETIC_AGGS:
            errors.append(f"'{measure.agg}' cannot be combined with arithmetic; use sum, avg, min, max or median")
        if measure.column is None:
            errors.append(f"Measure '{measure.alias}' combines columns but has no 'column'")
        elif kind is not None and kind != "numeric":
            errors.append(f"'{measure.column}' must be numeric to be combined with another column")
        other_kind = schema.get(measure.other_column)
        if other_kind is None:
            errors.append(f"Unknown column '{measure.other_column}' in measure '{measure.alias}'")
        elif other_kind != "numeric":
            errors.append(f"'{measure.other_column}' must be numeric, but is {other_kind}")

    if measure.share:
        if measure.agg not in SHARE_AGGS:
            errors.append(f"'share' works with sum or count, not '{measure.agg}'")
        if not group_by:
            errors.append(f"'share' on measure '{measure.alias}' needs at least one group_by column")


def validate_plan(plan: QueryPlan, schema: dict[str, str]) -> None:
    """Check a plan against the dataset schema ({column name: kind}). Raises PlanValidationError."""
    errors: list[str] = []

    for column in plan.group_by:
        if column not in schema:
            errors.append(f"Unknown column '{column}' in group_by")

    aliases: set[str] = set()
    for measure in plan.measures:
        if measure.alias in aliases:
            errors.append(f"Duplicate measure alias '{measure.alias}'")
        aliases.add(measure.alias)
        if measure.alias in plan.group_by:
            errors.append(f"Alias '{measure.alias}' clashes with a group_by column")
        _check_measure(measure, schema, plan.group_by, errors)

    for flt in plan.filters:
        _check_filter(flt, schema, errors)

    if plan.order_by is not None and plan.order_by.field not in {*plan.group_by, *aliases}:
        errors.append(f"order_by field '{plan.order_by.field}' must be a group_by column or a measure alias")

    if errors:
        raise PlanValidationError(errors)