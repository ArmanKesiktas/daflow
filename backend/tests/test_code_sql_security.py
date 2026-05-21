"""
Property-based tests for the CodeSQLProcessor SQL security filter.

Feature: workflow-editor-upgrade, Property 1: SQL security filter blocks all dangerous statements

**Validates: Requirements 9.5, 9.6**

For any SQL query string containing DROP, DELETE, ALTER, INSERT, UPDATE, CREATE, or TRUNCATE
keywords, the Code Node SHALL reject execution and return a security error.
"""
import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from app.nodes.utility.code_sql import CodeSQLProcessor


# The set of blocked SQL keywords
BLOCKED_KEYWORDS = ["DROP", "DELETE", "ALTER", "INSERT", "UPDATE", "CREATE", "TRUNCATE"]


# --- Strategies ---

# Strategy: generate a random SQL-like string that contains at least one blocked keyword
def sql_with_blocked_keyword():
    """Generate random SQL strings that contain at least one blocked keyword."""
    keyword = st.sampled_from(BLOCKED_KEYWORDS)
    # Random prefix/suffix to simulate realistic query fragments
    prefix = st.from_regex(r"[A-Za-z0-9_ ]{0,30}", fullmatch=True)
    suffix = st.from_regex(r"[A-Za-z0-9_ ]{0,30}", fullmatch=True)

    return st.tuples(prefix, keyword, suffix).map(
        lambda parts: f"{parts[0]} {parts[1]} {parts[2]}".strip()
    )


# Strategy: generate blocked keyword in various case combinations
def sql_with_mixed_case_keyword():
    """Generate SQL strings with blocked keywords in random case."""
    keyword = st.sampled_from(BLOCKED_KEYWORDS)
    # Randomize case of each character in the keyword
    mixed_case_keyword = keyword.flatmap(
        lambda kw: st.tuples(*[st.sampled_from([c.lower(), c.upper()]) for c in kw]).map(
            lambda chars: "".join(chars)
        )
    )
    prefix = st.from_regex(r"[A-Za-z_ ]{0,20}", fullmatch=True)
    suffix = st.from_regex(r"[A-Za-z0-9_() ]{0,20}", fullmatch=True)

    return st.tuples(prefix, mixed_case_keyword, suffix).map(
        lambda parts: f"{parts[0]} {parts[1]} {parts[2]}".strip()
    )


# --- Property Tests ---

class TestSQLSecurityFilterProperty:
    """Property 1: SQL security filter blocks all dangerous statements."""

    @given(query=sql_with_blocked_keyword())
    @settings(max_examples=100)
    def test_blocks_queries_with_blocked_keywords(self, query: str):
        """
        Property: Any SQL string containing a blocked keyword as a token
        must be rejected by the security filter.

        **Validates: Requirements 9.5, 9.6**
        """
        # Ensure the query is non-empty after stripping
        assume(len(query.strip()) > 0)

        # Verify that at least one blocked keyword exists as a token
        tokens = set(query.upper().split())
        assume(tokens & set(BLOCKED_KEYWORDS))

        with pytest.raises(ValueError, match="Security error"):
            CodeSQLProcessor.check_sql_security(query)

    @given(query=sql_with_mixed_case_keyword())
    @settings(max_examples=100)
    def test_blocks_keywords_regardless_of_case(self, query: str):
        """
        Property: The security filter is case-insensitive — blocked keywords
        in any case combination must be rejected.

        **Validates: Requirements 9.5, 9.6**
        """
        assume(len(query.strip()) > 0)

        # Verify that at least one blocked keyword exists as a token (case-insensitive)
        tokens = set(query.upper().split())
        assume(tokens & set(BLOCKED_KEYWORDS))

        with pytest.raises(ValueError, match="Security error"):
            CodeSQLProcessor.check_sql_security(query)

    @given(
        keyword=st.sampled_from(BLOCKED_KEYWORDS),
        table_name=st.from_regex(r"[a-z][a-z0-9_]{2,15}", fullmatch=True),
    )
    @settings(max_examples=100)
    def test_blocks_realistic_dangerous_statements(self, keyword: str, table_name: str):
        """
        Property: Realistic dangerous SQL statements (e.g., DROP TABLE x,
        DELETE FROM y) are always blocked.

        **Validates: Requirements 9.5, 9.6**
        """
        # Build realistic dangerous queries for each keyword
        templates = {
            "DROP": f"DROP TABLE {table_name}",
            "DELETE": f"DELETE FROM {table_name} WHERE id > 0",
            "ALTER": f"ALTER TABLE {table_name} ADD COLUMN x INT",
            "INSERT": f"INSERT INTO {table_name} VALUES (1, 2, 3)",
            "UPDATE": f"UPDATE {table_name} SET col = 1",
            "CREATE": f"CREATE TABLE {table_name} (id INT)",
            "TRUNCATE": f"TRUNCATE TABLE {table_name}",
        }
        query = templates[keyword]

        with pytest.raises(ValueError, match="Security error"):
            CodeSQLProcessor.check_sql_security(query)


class TestSQLSecurityFilterValidQueries:
    """Verify that valid SELECT queries pass through the security filter."""

    @given(
        columns=st.from_regex(r"[a-z][a-z0-9_, ]{1,30}", fullmatch=True),
    )
    @settings(max_examples=50)
    def test_allows_select_queries(self, columns: str):
        """
        Valid SELECT queries should not be blocked by the security filter.

        **Validates: Requirements 9.6**
        """
        query = f"SELECT {columns} FROM input_data"

        # Ensure the generated columns don't accidentally contain a blocked keyword
        tokens = set(query.upper().split())
        assume(not (tokens & set(BLOCKED_KEYWORDS)))

        # Should not raise
        CodeSQLProcessor.check_sql_security(query)

    def test_allows_simple_select_star(self):
        """SELECT * FROM input_data should pass."""
        CodeSQLProcessor.check_sql_security("SELECT * FROM input_data")

    def test_allows_cte_query(self):
        """WITH (CTE) queries should pass."""
        query = "WITH cte AS (SELECT * FROM input_data) SELECT * FROM cte"
        CodeSQLProcessor.check_sql_security(query)

    def test_allows_select_with_where(self):
        """SELECT with WHERE clause should pass."""
        query = "SELECT col1, col2 FROM input_data WHERE col1 > 10"
        CodeSQLProcessor.check_sql_security(query)

    def test_allows_select_with_aggregation(self):
        """SELECT with GROUP BY and aggregation should pass."""
        query = "SELECT col1, COUNT(*) FROM input_data GROUP BY col1"
        CodeSQLProcessor.check_sql_security(query)
