from typing import Any

import duckdb
import pandas as pd

from app.analytics.plan import Aggregation, FilterOp, Measure, QueryPlan
from app.analytics.validator import validate_plan
from app.profiling.profile import profile_dataframe

TABLE = "data"

_AGG_SQL = {
    Aggregation.SUM: "SUM",
    Aggregation.AVG: "AVG",
    Aggregation.MIN: "MIN",
    Aggregation.MAX: "MAX",
    Aggregation.COUNT: "COUNT",
}

_OP_SQL = {
    FilterOp.EQ: "=",
    FilterOp.NE: "<>",
    FilterOp.GT: ">",
    FilterOp.GTE: ">=",
    FilterOp.LT: "<",
    FilterOp.LTE: "<=",
}


def _quote(name: str) -> str:
    """Quote an identifier. Names are already validated against the real schema."""
    return '"' + name.replace('"', '""') + '"'


def _measure_sql(measure: Measure) -> str:
    if measure.agg == Aggregation.COUNT_DISTINCT:
        expression = f"COUNT(DISTINCT {_quote(str(measure.column))})"
    elif measure.column is None:
        expression = "COUNT(*)"
    else:
        expression = f"{_AGG_SQL[measure.agg]}({_quote(measure.column)})"
    return f"{expression} AS {_quote(measure.alias)}"


def compile_plan(plan: QueryPlan) -> tuple[str, list[Any]]:
    """Turn a validated plan into parameterized SQL. Values go in params, never in the SQL text."""
    params: list[Any] = []
    select_parts = [_quote(c) for c in plan.group_by] + [_measure_sql(m) for m in plan.measures]
    sql = f"SELECT {', '.join(select_parts)} FROM {TABLE}"

    clauses: list[str] = []
    for flt in plan.filters:
        column = _quote(flt.column)
        if flt.op == FilterOp.IN:
            values = flt.value if isinstance(flt.value, list) else [flt.value]
            clauses.append(f"{column} IN ({', '.join('?' for _ in values)})")
            params.extend(values)
        else:
            clauses.append(f"{column} {_OP_SQL[flt.op]} ?")
            params.append(flt.value)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)

    if plan.group_by:
        sql += " GROUP BY " + ", ".join(_quote(c) for c in plan.group_by)
    if plan.order_by is not None:
        sql += f" ORDER BY {_quote(plan.order_by.field)} {plan.order_by.direction.value.upper()}"
    sql += f" LIMIT {int(plan.limit)}"
    return sql, params


def execute_plan(df: pd.DataFrame, plan: QueryPlan) -> dict[str, Any]:
    """Validate the plan against the data, then run it. An invalid plan never reaches DuckDB."""
    schema = {c["name"]: c["kind"] for c in profile_dataframe(df)["columns"]}
    validate_plan(plan, schema)
    sql, params = compile_plan(plan)

    connection = duckdb.connect(":memory:")
    try:
        connection.register(TABLE, df)
        cursor = connection.execute(sql, params)
        columns = [description[0] for description in cursor.description]
        rows = [list(row) for row in cursor.fetchall()]
    finally:
        connection.close()

    return {"columns": columns, "rows": rows, "row_count": len(rows)}