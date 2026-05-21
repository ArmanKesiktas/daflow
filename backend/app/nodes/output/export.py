"""
Output node — exports upstream DataFrame to Excel, CSV, or JSON format.

Generates the file in memory, optionally uploads to Supabase storage,
and returns a download URL or base64-encoded file content.
"""
import base64
import io
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import pandas as pd

from app.nodes.base import BaseNodeProcessor
from app.config import settings


class OutputExportProcessor(BaseNodeProcessor):
    """
    Output node — exports a DataFrame to Excel (.xlsx), CSV (.csv), or JSON (.json).

    Config keys:
        format          (str):  'xlsx' | 'csv' | 'json' (default: 'xlsx')
        filename        (str):  base filename without extension (default: 'output')
        columns         (list): column names to include; empty = all columns
        include_charts  (bool): include chart data in Excel export (default: False)
        include_summary (bool): include summary statistics sheet (default: False)
        save_to_workspace (bool): upload to Supabase storage (default: False)
        workspace_id    (str):  workspace ID for storage path (optional)
        user_id         (str):  user ID for storage path (optional)
    """

    input_schema = {"dataframe": "DataFrame"}
    output_schema = {
        "download_url": "str",
        "file_base64": "str",
        "file_size": "int",
        "filename": "str",
        "mime_type": "str",
        "dataframe": "DataFrame",
    }

    # Supported formats and their MIME types
    FORMAT_MIME_MAP = {
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "csv": "text/csv",
        "json": "application/json",
    }

    def execute(self, inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        # ── Validate upstream data ────────────────────────────────────
        df = inputs.get("dataframe")
        if df is None or not isinstance(df, pd.DataFrame):
            raise ValueError(
                "Export Output: No upstream data available. "
                "Please connect a data source or processing node upstream."
            )

        if df.empty:
            raise ValueError(
                "Export Output: Upstream DataFrame is empty. "
                "No data to export."
            )

        # ── Read config ───────────────────────────────────────────────
        fmt: str = config.get("format", "xlsx").lower()
        if fmt not in self.FORMAT_MIME_MAP:
            raise ValueError(
                f"Export Output: Unsupported format '{fmt}'. "
                f"Supported formats: {', '.join(self.FORMAT_MIME_MAP.keys())}"
            )

        filename_base: str = config.get("filename", "output").strip() or "output"
        columns: List[str] = config.get("columns", [])
        include_summary: bool = config.get("include_summary", False)
        save_to_workspace: bool = config.get("save_to_workspace", False)
        workspace_id: str = config.get("workspace_id", "")
        user_id: str = config.get("user_id", "")

        # ── Filter columns if specified ───────────────────────────────
        export_df = self._filter_columns(df, columns)

        # ── Generate file bytes ───────────────────────────────────────
        file_bytes = self._generate_file(export_df, fmt, include_summary)
        full_filename = f"{filename_base}.{fmt}"
        mime_type = self.FORMAT_MIME_MAP[fmt]

        # ── Upload to Supabase storage or return base64 ───────────────
        download_url: Optional[str] = None
        if save_to_workspace:
            download_url = self._upload_to_storage(
                file_bytes, full_filename, mime_type, user_id, workspace_id
            )

        # Always provide base64 for immediate download
        file_base64 = base64.b64encode(file_bytes).decode("utf-8")

        return {
            "download_url": download_url or "",
            "file_base64": file_base64,
            "file_size": len(file_bytes),
            "filename": full_filename,
            "mime_type": mime_type,
            "dataframe": df,  # Pass through original DataFrame for downstream nodes
        }

    # ── Private helpers ───────────────────────────────────────────────────────

    def _filter_columns(self, df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
        """Filter DataFrame to specified columns. Returns all columns if list is empty."""
        if not columns:
            return df

        # Only keep columns that actually exist in the DataFrame
        valid_columns = [col for col in columns if col in df.columns]
        if not valid_columns:
            return df  # Fall back to all columns if none match

        return df[valid_columns]

    def _generate_file(
        self, df: pd.DataFrame, fmt: str, include_summary: bool
    ) -> bytes:
        """Generate file bytes in the specified format."""
        if fmt == "xlsx":
            return self._generate_excel(df, include_summary)
        elif fmt == "csv":
            return self._generate_csv(df)
        elif fmt == "json":
            return self._generate_json(df)
        else:
            raise ValueError(f"Unsupported format: {fmt}")

    def _generate_excel(self, df: pd.DataFrame, include_summary: bool) -> bytes:
        """Generate Excel file with optional summary statistics sheet."""
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Data", index=False)

            if include_summary:
                summary = df.describe(include="all").reset_index()
                summary.to_excel(writer, sheet_name="Summary", index=False)

        buffer.seek(0)
        return buffer.getvalue()

    def _generate_csv(self, df: pd.DataFrame) -> bytes:
        """Generate CSV file bytes."""
        buffer = io.StringIO()
        df.to_csv(buffer, index=False)
        return buffer.getvalue().encode("utf-8")

    def _generate_json(self, df: pd.DataFrame) -> bytes:
        """Generate JSON file bytes with records orientation."""
        # Use records orientation for readability
        json_str = df.to_json(orient="records", indent=2, date_format="iso")
        return json_str.encode("utf-8")

    def _upload_to_storage(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
        user_id: str,
        workspace_id: str,
    ) -> str:
        """Upload file to Supabase storage and return the download URL."""
        from app.services.supabase_service import get_supabase_client

        supabase = get_supabase_client()
        if supabase is None:
            # DEV_MODE — no Supabase available, skip upload
            return ""

        # Build storage path: user_id/exports/timestamp_filename
        export_id = uuid.uuid4().hex[:8]
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        path_prefix = user_id or "anonymous"
        if workspace_id:
            path_prefix = f"{workspace_id}/{path_prefix}"

        storage_path = f"{path_prefix}/exports/{timestamp}_{export_id}_{filename}"

        try:
            # Upload to the outputs bucket
            supabase.storage.from_(settings.STORAGE_BUCKET_OUTPUTS).upload(
                storage_path, file_bytes, {"content-type": mime_type}
            )

            # Generate a signed URL (valid for 1 hour)
            signed = supabase.storage.from_(settings.STORAGE_BUCKET_OUTPUTS).create_signed_url(
                storage_path, 3600  # 1 hour expiry
            )

            # The signed URL response format may vary by supabase-py version
            if isinstance(signed, dict):
                return signed.get("signedURL", signed.get("signedUrl", ""))
            return str(signed) if signed else ""
        except Exception:
            # Storage upload failed (network issue, bucket not found, etc.)
            # Return empty URL — the base64 content is still available for download
            return ""
