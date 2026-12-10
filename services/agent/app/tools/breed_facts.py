"""SQL tool over the dog_breeds table (Postgres).

The SQL is validated (single read-only SELECT on dog_breeds) but not executed yet.
"""
import sqlglot
from langchain_core.tools import tool
from sqlglot import exp

ALLOWED_TABLES = {"dog_breeds"}

# Nodes that write, change schema, lock rows or aren't plain queries. Checked across the
# whole tree, because e.g. "WITH x AS (DELETE ... RETURNING *) SELECT ..." and
# "SELECT ... INTO new_table" both parse as a SELECT at the top level.
FORBIDDEN_NODES = (
    exp.Insert, exp.Update, exp.Delete, exp.Merge,           # writes
    exp.Create, exp.Drop, exp.Alter, exp.TruncateTable,      # schema changes
    exp.Into,                                                # SELECT ... INTO creates a table
    exp.Lock,                                                # SELECT ... FOR UPDATE / SHARE
    exp.Copy, exp.Grant, exp.Set, exp.Command,               # COPY, GRANT, SET, anything unparsed
    exp.Transaction, exp.Commit, exp.Rollback,
)

# Server-side functions that sleep, read files, change settings or reach other databases.
FORBIDDEN_FUNCTION_PREFIXES = ("pg_", "lo_", "dblink", "set_config", "current_setting")


class SQLValidationError(ValueError):
    pass


def validate_select(sql: str) -> str:
    """Check that `sql` is exactly one read-only SELECT over the allowed tables.

    Returns the statement re-rendered as Postgres SQL (comments and trailing ';'
    dropped). Raises SQLValidationError with a message the model can act on.
    """
    if not sql or not sql.strip():
        raise SQLValidationError("empty query")
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except sqlglot.errors.ParseError as e:
        raise SQLValidationError(f"could not parse SQL: {e}") from None

    if len(statements) != 1:
        raise SQLValidationError(f"expected exactly one statement, got {len(statements)}")
    stmt = statements[0]

    # Select, or UNION / INTERSECT / EXCEPT of selects. WITH ... SELECT is a Select.
    if not isinstance(stmt, exp.Query):
        raise SQLValidationError(f"only SELECT queries are allowed, got {stmt.key.upper()}")

    for node in stmt.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise SQLValidationError(f"{node.key.upper()} is not allowed; use a plain SELECT")
        if isinstance(node, exp.Func):
            name = (node.name if isinstance(node, exp.Anonymous) else node.sql_name()).lower()
            if name.startswith(FORBIDDEN_FUNCTION_PREFIXES):
                raise SQLValidationError(f"function {name}() is not allowed")

    cte_names = {cte.alias_or_name.lower() for cte in stmt.find_all(exp.CTE)}
    for table in stmt.find_all(exp.Table):
        name = table.name.lower()
        if name in cte_names:
            continue
        if table.db and table.db.lower() != "public":
            raise SQLValidationError(f"table {table.sql(dialect='postgres')} is not allowed")
        if name not in ALLOWED_TABLES:
            raise SQLValidationError(
                f"table {name!r} is not allowed; query {', '.join(sorted(ALLOWED_TABLES))}"
            )

    return stmt.sql(dialect="postgres")


@tool("breed_database")
def breed_database(sql: str) -> str:
    """Run a read-only SQL SELECT against the dog_breeds table and return the rows.

    Use for exact facts and numbers (height, lifespan, country of origin, colours,
    traits, health problems) and for filtering, ranking or counting across breeds.

    Input: one PostgreSQL SELECT statement on dog_breeds.
    """
    try:
        query = validate_select(sql)
    except SQLValidationError as e:
        # "SQL error" prefix: the system prompt tells the agent to fix the query and retry.
        return f"SQL error: {e}"
    # TODO: run `query` in a read-only transaction against Postgres,
    # cap the row count, and format the rows as text.
    return f"[placeholder breed_database] validated SQL, would run:\n{query}\n(no rows: execution not implemented yet)"
