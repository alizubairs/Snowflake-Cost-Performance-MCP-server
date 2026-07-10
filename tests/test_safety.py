import pytest

from snowflake_cost_mcp.safety import UnsafeQueryError, assert_readonly_select


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM snowflake.account_usage.query_history LIMIT 10",
        "  select 1  ",
        "WITH x AS (SELECT 1) SELECT * FROM x",
    ],
)
def test_allows_plain_selects(sql):
    assert_readonly_select(sql)  # should not raise


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE foo",
        "INSERT INTO foo VALUES (1)",
        "SELECT 1; DROP TABLE foo",
        "UPDATE foo SET x = 1",
        "CALL some_procedure()",
        "GRANT SELECT ON foo TO ROLE bar",
        "USE ROLE ACCOUNTADMIN",
    ],
)
def test_rejects_unsafe_statements(sql):
    with pytest.raises(UnsafeQueryError):
        assert_readonly_select(sql)
