from app.analytics.plan import Aggregation, Filter, FilterOp, QueryPlan

ORDERED_KINDS = {"numeric", "datetime"}
RANGE_OPS = {FilterOp.GT, FilterOp.GTE, FilterOp.LT, FilterOp.LTE}
MAX_IN_VALUES = 100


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

        if measure.column is None:
            if measure.agg != Aggregation.COUNT:
                errors.append(f"Aggregation '{measure.agg}' needs a column")
            continue

        kind = schema.get(measure.column)
        if kind is None:
            errors.append(f"Unknown column '{measure.column}' in measure '{measure.alias}'")
        elif measure.agg in (Aggregation.SUM, Aggregation.AVG) and kind != "numeric":
            errors.append(f"'{measure.agg}' needs a numeric column, but '{measure.column}' is {kind}")
        elif measure.agg in (Aggregation.MIN, Aggregation.MAX) and kind not in ORDERED_KINDS:
            errors.append(f"'{measure.agg}' needs a numeric or datetime column, but '{measure.column}' is {kind}")

    for flt in plan.filters:
        _check_filter(flt, schema, errors)

    if plan.order_by is not None and plan.order_by.field not in {*plan.group_by, *aliases}:
        errors.append(f"order_by field '{plan.order_by.field}' must be a group_by column or a measure alias")

    if errors:
        raise PlanValidationError(errors)