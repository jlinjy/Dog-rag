import pytest

from app.tools.breed_facts import SQLValidationError, breed_database, validate_select


@pytest.mark.parametrize("sql", [
    "SELECT breed FROM dog_breeds WHERE longevity_max_yrs > 14",
    "select breed from dog_breeds where 'blue' = any(eye_color);",
    "SELECT breed FROM dog_breeds WHERE character_traits @> ARRAY['loyal','playful']",
    "SELECT breed, height_max_in FROM dog_breeds ORDER BY height_max_in DESC LIMIT 5",
    "SELECT count(*) FROM public.dog_breeds",
    "WITH tall AS (SELECT * FROM dog_breeds WHERE height_min_in > 25) SELECT breed FROM tall",
    "SELECT breed FROM dog_breeds WHERE height_max_in < 12 UNION SELECT breed FROM dog_breeds WHERE longevity_min_yrs > 14",
    "SELECT breed FROM dog_breeds -- trailing comment",
])
def test_allows_read_only_selects(sql):
    assert validate_select(sql).upper().startswith(("SELECT", "WITH"))


@pytest.mark.parametrize("sql, reason", [
    ("", "empty"),
    ("SELECT 1; DROP TABLE dog_breeds", "exactly one statement"),
    ("DROP TABLE dog_breeds", "only SELECT"),
    ("DELETE FROM dog_breeds", "only SELECT"),
    ("UPDATE dog_breeds SET breed = 'x'", "only SELECT"),
    ("INSERT INTO dog_breeds (breed) VALUES ('x')", "only SELECT"),
    ("WITH x AS (DELETE FROM dog_breeds RETURNING *) SELECT * FROM x", "DELETE"),
    ("SELECT * INTO copy_of_breeds FROM dog_breeds", "INTO"),
    ("SELECT breed FROM dog_breeds FOR UPDATE", "LOCK"),
    ("SET role postgres", "only SELECT"),
    ("VACUUM", "only SELECT"),
    ("SELECT content FROM chunks", "'chunks' is not allowed"),
    ("SELECT * FROM pg_catalog.pg_user", "not allowed"),
    ("SELECT pg_sleep(10)", "pg_sleep"),
    ("SELECT pg_read_file('/etc/passwd')", "pg_read_file"),
    ("SELECT set_config('x', 'y', false)", "set_config"),
    ("SELEC breed FROM dog_breeds", "parse"),
])
def test_rejects_everything_else(sql, reason):
    with pytest.raises(SQLValidationError, match=reason):
        validate_select(sql)


def test_tool_returns_sql_error_instead_of_raising():
    out = breed_database.invoke({"sql": "DROP TABLE dog_breeds"})
    assert out.startswith("SQL error:")
