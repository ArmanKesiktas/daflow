"""
Property-based tests for OutputExportProcessor serialization round-trip.

Feature: workflow-editor-upgrade, Property 3: Output node format serialization round-trip

**Validates: Requirements 8.4**

For any valid DataFrame, exporting to CSV and re-reading the CSV SHALL produce
a DataFrame with the same column names and row count as the original.
Also tests xlsx and json formats for basic round-trip.
"""
import io
import json

import pandas as pd
import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st
from hypothesis.extra.pandas import column, data_frames, range_indexes

from app.nodes.output.export import OutputExportProcessor


# ─── Strategies ───────────────────────────────────────────────────────────────

# Generate valid Python identifiers as column names (avoids empty strings, special chars)
valid_column_names = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="_"),
    min_size=1,
    max_size=20,
).filter(lambda s: s[0].isalpha() or s[0] == "_")

# Strategy for generating random DataFrames with mixed data types
random_dataframes = st.builds(
    lambda cols, n_rows: _build_dataframe(cols, n_rows),
    cols=st.lists(
        st.tuples(
            valid_column_names,
            st.sampled_from(["int", "float", "str"]),
        ),
        min_size=1,
        max_size=8,
        unique_by=lambda x: x[0],  # unique column names
    ),
    n_rows=st.integers(min_value=1, max_value=50),
)


def _build_dataframe(cols: list, n_rows: int) -> pd.DataFrame:
    """Build a DataFrame from column specs."""
    import random
    import string

    data = {}
    for col_name, dtype in cols:
        if dtype == "int":
            data[col_name] = [random.randint(-1000, 1000) for _ in range(n_rows)]
        elif dtype == "float":
            data[col_name] = [random.uniform(-1000.0, 1000.0) for _ in range(n_rows)]
        elif dtype == "str":
            data[col_name] = [
                "".join(random.choices(string.ascii_letters + string.digits, k=random.randint(1, 10)))
                for _ in range(n_rows)
            ]
    return pd.DataFrame(data)


# ─── Property Tests ──────────────────────────────────────────────────────────


class TestOutputFormatSerializationRoundTrip:
    """
    Property 3: Output node format serialization round-trip

    For any valid DataFrame, exporting and re-reading SHALL produce a DataFrame
    with the same column names and row count.
    """

    @given(df=random_dataframes)
    @settings(max_examples=100)
    def test_csv_round_trip_preserves_columns_and_row_count(self, df: pd.DataFrame):
        """
        CSV export round-trip: column names and row count are preserved.

        **Validates: Requirements 8.4**
        """
        processor = OutputExportProcessor()

        # Export to CSV
        result = processor.execute(
            inputs={"dataframe": df},
            config={"format": "csv", "filename": "test_output"},
        )

        # Re-read the CSV from the base64-encoded output
        import base64

        csv_bytes = base64.b64decode(result["file_base64"])
        re_read_df = pd.read_csv(io.BytesIO(csv_bytes))

        # Verify same column names
        assert list(re_read_df.columns) == list(df.columns), (
            f"Column mismatch: expected {list(df.columns)}, got {list(re_read_df.columns)}"
        )

        # Verify same row count
        assert len(re_read_df) == len(df), (
            f"Row count mismatch: expected {len(df)}, got {len(re_read_df)}"
        )

    @given(df=random_dataframes)
    @settings(max_examples=100)
    def test_xlsx_round_trip_preserves_columns_and_row_count(self, df: pd.DataFrame):
        """
        Excel export round-trip: column names and row count are preserved.

        **Validates: Requirements 8.4**
        """
        processor = OutputExportProcessor()

        # Export to xlsx
        result = processor.execute(
            inputs={"dataframe": df},
            config={"format": "xlsx", "filename": "test_output"},
        )

        # Re-read the Excel file
        import base64

        xlsx_bytes = base64.b64decode(result["file_base64"])
        re_read_df = pd.read_excel(io.BytesIO(xlsx_bytes))

        # Verify same column names
        assert list(re_read_df.columns) == list(df.columns), (
            f"Column mismatch: expected {list(df.columns)}, got {list(re_read_df.columns)}"
        )

        # Verify same row count
        assert len(re_read_df) == len(df), (
            f"Row count mismatch: expected {len(df)}, got {len(re_read_df)}"
        )

    @given(df=random_dataframes)
    @settings(max_examples=100)
    def test_json_round_trip_preserves_columns_and_row_count(self, df: pd.DataFrame):
        """
        JSON export round-trip: column names and row count are preserved.

        **Validates: Requirements 8.4**
        """
        processor = OutputExportProcessor()

        # Export to JSON
        result = processor.execute(
            inputs={"dataframe": df},
            config={"format": "json", "filename": "test_output"},
        )

        # Re-read the JSON
        import base64

        json_bytes = base64.b64decode(result["file_base64"])
        records = json.loads(json_bytes.decode("utf-8"))
        re_read_df = pd.DataFrame(records)

        # Verify same column names
        assert list(re_read_df.columns) == list(df.columns), (
            f"Column mismatch: expected {list(df.columns)}, got {list(re_read_df.columns)}"
        )

        # Verify same row count
        assert len(re_read_df) == len(df), (
            f"Row count mismatch: expected {len(df)}, got {len(re_read_df)}"
        )
