"""
Property-based tests for CodeSQLProcessor SQL round-trip data preservation.

Feature: workflow-editor-upgrade, Property 2: SQL round-trip preserves data types

**Validates: Requirements 9.4, 9.8**

For any valid pandas DataFrame registered as `input_data`, executing
`SELECT * FROM input_data` SHALL return a DataFrame with equivalent
column names, row count, and data types as the original.
"""
import pandas as pd
import numpy as np
import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from app.nodes.utility.code_sql import CodeSQLProcessor


# ─── Strategies ───────────────────────────────────────────────────────────────

# Generate valid column names: start with a letter or underscore, alphanumeric after
valid_column_names = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll"), whitelist_characters="_abcdefghijklmnopqrstuvwxyz"),
    min_size=1,
    max_size=15,
).filter(lambda s: s[0].isalpha() or s[0] == "_")


# Strategy to generate a column of integer data
def _int_column(n_rows: int):
    return st.lists(
        st.integers(min_value=-10000, max_value=10000),
        min_size=n_rows,
        max_size=n_rows,
    )


# Strategy to generate a column of float data
def _float_column(n_rows: int):
    return st.lists(
        st.floats(min_value=-10000.0, max_value=10000.0, allow_nan=False, allow_infinity=False),
        min_size=n_rows,
        max_size=n_rows,
    )


# Strategy to generate a column of string data
def _str_column(n_rows: int):
    return st.lists(
        st.text(
            alphabet=st.characters(whitelist_categories=("L", "N")),
            min_size=1,
            max_size=15,
        ),
        min_size=n_rows,
        max_size=n_rows,
    )


@st.composite
def random_dataframes(draw):
    """Generate random DataFrames with mixed types (int, float, str)."""
    n_rows = draw(st.integers(min_value=1, max_value=50))
    col_specs = draw(
        st.lists(
            st.tuples(
                valid_column_names,
                st.sampled_from(["int", "float", "str"]),
            ),
            min_size=1,
            max_size=8,
            unique_by=lambda x: x[0],  # unique column names
        )
    )

    data = {}
    for col_name, dtype in col_specs:
        if dtype == "int":
            data[col_name] = draw(_int_column(n_rows))
        elif dtype == "float":
            data[col_name] = draw(_float_column(n_rows))
        elif dtype == "str":
            data[col_name] = draw(_str_column(n_rows))

    return pd.DataFrame(data)


# ─── Property Tests ──────────────────────────────────────────────────────────


class TestSQLRoundTripDataPreservation:
    """
    Property 2: SQL round-trip preserves data types

    For any valid pandas DataFrame registered as `input_data`, executing
    `SELECT * FROM input_data` SHALL return a DataFrame with equivalent
    column names, row count, and data types as the original.
    """

    @given(df=random_dataframes())
    @settings(max_examples=100)
    def test_select_star_preserves_column_names(self, df: pd.DataFrame):
        """
        SELECT * FROM input_data preserves all column names.

        **Validates: Requirements 9.4, 9.8**
        """
        processor = CodeSQLProcessor()
        result = processor.execute(
            inputs={"dataframe": df},
            config={"query": "SELECT * FROM input_data"},
        )

        result_df = result["dataframe"]

        assert list(result_df.columns) == list(df.columns), (
            f"Column names mismatch: expected {list(df.columns)}, got {list(result_df.columns)}"
        )

    @given(df=random_dataframes())
    @settings(max_examples=100)
    def test_select_star_preserves_row_count(self, df: pd.DataFrame):
        """
        SELECT * FROM input_data preserves the row count.

        **Validates: Requirements 9.4, 9.8**
        """
        processor = CodeSQLProcessor()
        result = processor.execute(
            inputs={"dataframe": df},
            config={"query": "SELECT * FROM input_data"},
        )

        result_df = result["dataframe"]

        assert len(result_df) == len(df), (
            f"Row count mismatch: expected {len(df)}, got {len(result_df)}"
        )

    @given(df=random_dataframes())
    @settings(max_examples=100)
    def test_select_star_preserves_data_types(self, df: pd.DataFrame):
        """
        SELECT * FROM input_data preserves pandas data types for basic types
        (int64, float64, object/str).

        DuckDB should preserve these fundamental pandas dtypes through the
        round-trip: int -> int64, float -> float64, str -> object.

        **Validates: Requirements 9.4, 9.8**
        """
        processor = CodeSQLProcessor()
        result = processor.execute(
            inputs={"dataframe": df},
            config={"query": "SELECT * FROM input_data"},
        )

        result_df = result["dataframe"]

        for col in df.columns:
            original_dtype = df[col].dtype
            result_dtype = result_df[col].dtype

            if pd.api.types.is_integer_dtype(original_dtype):
                assert pd.api.types.is_integer_dtype(result_dtype), (
                    f"Column '{col}': expected integer dtype, got {result_dtype}"
                )
            elif pd.api.types.is_float_dtype(original_dtype):
                assert pd.api.types.is_float_dtype(result_dtype), (
                    f"Column '{col}': expected float dtype, got {result_dtype}"
                )
            elif pd.api.types.is_string_dtype(original_dtype) or pd.api.types.is_object_dtype(original_dtype):
                assert pd.api.types.is_string_dtype(result_dtype) or pd.api.types.is_object_dtype(result_dtype), (
                    f"Column '{col}': expected string/object dtype, got {result_dtype}"
                )

    @given(df=random_dataframes())
    @settings(max_examples=100)
    def test_select_star_returns_correct_metadata(self, df: pd.DataFrame):
        """
        The processor returns correct row_count and column_count metadata.

        **Validates: Requirements 9.4, 9.8**
        """
        processor = CodeSQLProcessor()
        result = processor.execute(
            inputs={"dataframe": df},
            config={"query": "SELECT * FROM input_data"},
        )

        assert result["row_count"] == len(df), (
            f"row_count mismatch: expected {len(df)}, got {result['row_count']}"
        )
        assert result["column_count"] == len(df.columns), (
            f"column_count mismatch: expected {len(df.columns)}, got {result['column_count']}"
        )
