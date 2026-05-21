"""
Code Node — SQL Mode processor.

Executes user-provided SQL SELECT queries against upstream DataFrames
using DuckDB's in-memory engine.
"""
from typing import Any, Dict

import duckdb
import pandas as pd

from app.nodes.base import BaseNodeProcessor


class CodeSQLProcessor(BaseNodeProcessor):
    """
    Executes a SQL query against the upstream DataFrame using DuckDB.

    The upstream DataFrame is registered as the table `input_data`.
    Only SELECT and WITH (CTE) statements are permitted.
    """

    input_schema = {"dataframe": "DataFrame"}
    output_schema = {
        "dataframe": "DataFrame",
        "row_count": "int",
        "column_count": "int",
    }

    BLOCKED_KEYWORDS = {"DROP", "DELETE", "ALTER", "INSERT", "UPDATE", "CREATE", "TRUNCATE"}

    @classmethod
    def check_sql_security(cls, query: str) -> None:
        """
        Check that the SQL query does not contain any blocked keywords.

        Raises ValueError if a dangerous statement keyword is found.
        Only SELECT and WITH (CTE) statements are allowed.
        """
        normalized = " ".join(query.strip().upper().rstrip(";").split())
        # Check each word token for blocked keywords
        tokens = set(normalized.split())
        blocked_found = tokens & cls.BLOCKED_KEYWORDS
        if blocked_found:
            raise ValueError(
                f"Security error: Only SELECT and WITH (CTE) statements are allowed. "
                f"Blocked keyword(s) detected: {', '.join(sorted(blocked_found))}"
            )

    def execute(self, inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        # Validate inputs
        self.validate_inputs(inputs)

        df = inputs["dataframe"]
        if not isinstance(df, pd.DataFrame):
            raise ValueError("CodeSQLProcessor: input 'dataframe' must be a pandas DataFrame.")

        query = config.get("query", "").strip()
        if not query:
            raise ValueError("CodeSQLProcessor: 'query' config is required and cannot be empty.")

        # Security filter: block dangerous SQL statements
        self.check_sql_security(query)

        # Execute the query with DuckDB
        conn = duckdb.connect(":memory:")
        try:
            conn.register("input_data", df)
            result_df = conn.execute(query).fetchdf()
        except duckdb.Error as e:
            # Re-raise with descriptive message preserving DuckDB error info (line numbers etc.)
            raise ValueError(f"SQL execution error: {e}") from e
        finally:
            conn.close()

        return {
            "dataframe": result_df,
            "row_count": len(result_df),
            "column_count": len(result_df.columns),
        }
