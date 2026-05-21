"""
Dashboards routes — list all executions that produced a dashboard_config output
and manage SecureShare links for dashboard executions.
"""
from fastapi import APIRouter, Depends, HTTPException, Header, Query
import base64
import json
from types import SimpleNamespace
from typing import Any

from app.dependencies import get_current_user, get_supabase
from app.services.secure_share import (
    create_content_share,
    delete_content_share,
    has_content_permission,
    list_active_content_shares_for_current_user,
)
from app.services.workspace_service import is_workspace_not_ready, require_workspace_member

router = APIRouter()

DASHBOARD_LIST_LIMIT = 100
QUERY_CHUNK_SIZE = 50


def _dashboard_config_for_execution(supabase, execution_id: str) -> dict | None:
    node_result = _dashboard_node_outputs_for_executions(supabase, [execution_id])
    for row in node_result.data or []:
        output = row.get("output_json") or {}
        dashboard_config = output.get("dashboard_config")
        if isinstance(dashboard_config, dict) and dashboard_config.get("panels"):
            return dashboard_config
    return None


def _get_dashboard_execution(supabase, execution_id: str) -> dict:
    row = supabase.table("workflow_executions").select("*").eq("id", execution_id).single().execute().data
    if not row:
        raise HTTPException(404, "Dashboard not found")
    return row


def _require_dashboard_access(supabase, user: dict, execution_row: dict, permission: str = "view") -> None:
    if str(execution_row.get("user_id")) == str(user.get("id")):
        return
    workspace_id = execution_row.get("workspace_id")
    if workspace_id:
        require_workspace_member(supabase, user, workspace_id)
        return
    allowed, reason = has_content_permission(
        supabase,
        user,
        "dashboard",
        str(execution_row.get("id")),
        execution_row.get("user_id"),
        permission,
    )
    if not allowed:
        raise HTTPException(403, reason)


def _column_names(columns: Any) -> list[str]:
    if not isinstance(columns, list):
        return []
    names: list[str] = []
    for column in columns:
        if isinstance(column, dict) and column.get("name") is not None:
            names.append(str(column.get("name")))
        elif isinstance(column, str):
            names.append(column)
    return names


def _chart_type(panel_type: Any) -> str:
    value = str(panel_type or "").lower()
    if "line" in value or "time" in value or "trend" in value:
        return "line"
    if "area" in value:
        return "area"
    if "pie" in value:
        return "pie"
    if "donut" in value:
        return "donut"
    if "scatter" in value or "bubble" in value:
        return "scatter"
    if "heatmap" in value or "correlation" in value:
        return "heatmap"
    if "gauge" in value or "kpi" in value or "stat" in value:
        return "gauge"
    if "radar" in value:
        return "radar"
    return "bar"


def _filter_kind(filter_type: Any) -> str:
    value = str(filter_type or "").lower()
    if value in {"range", "date_range", "boolean", "multi_select"}:
        return value
    if value in {"numeric", "number"}:
        return "range"
    if value in {"date", "datetime"}:
        return "date_range"
    if value in {"bool"}:
        return "boolean"
    return "multi_select"


def _grid_number(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _chunks(values: list[str], size: int = QUERY_CHUNK_SIZE):
    for index in range(0, len(values), size):
        yield values[index:index + size]


def _dashboard_node_outputs_for_executions(supabase, execution_ids: list[str]):
    if not execution_ids:
        return SimpleNamespace(data=[])

    rows: list[dict] = []
    for chunk in _chunks(execution_ids):
        try:
            result = (
                supabase.table("node_execution_results")
                .select("execution_id, output_json")
                .eq("status", "success")
                .eq("node_type", "dashboard")
                .in_("execution_id", chunk)
                .execute()
            )
        except AttributeError:
            # DevStore compatibility only. Production Supabase supports in_().
            result = (
                supabase.table("node_execution_results")
                .select("execution_id, output_json")
                .eq("status", "success")
                .eq("node_type", "dashboard")
                .execute()
            )
            filtered = [row for row in (result.data or []) if row.get("execution_id") in set(chunk)]
            rows.extend(filtered)
            continue
        rows.extend(result.data or [])

    return SimpleNamespace(data=rows)


def _workflow_name_map(supabase, workflow_ids: set[str]) -> dict[str, str]:
    if not workflow_ids:
        return {}
    rows: list[dict] = []
    for chunk in _chunks(sorted(workflow_ids)):
        try:
            result = (
                supabase.table("workflows")
                .select("id, name")
                .in_("id", chunk)
                .execute()
            )
            rows.extend(result.data or [])
        except AttributeError:
            result = supabase.table("workflows").select("id, name").execute()
            rows.extend([row for row in (result.data or []) if row.get("id") in set(chunk)])
    return {str(row.get("id")): str(row.get("name") or "Untitled") for row in rows}


def _dashboard_definition(dashboard_config: dict) -> dict:
    source_data = dashboard_config.get("source_data") if isinstance(dashboard_config.get("source_data"), dict) else {}
    columns = source_data.get("columns", [])
    row_count = source_data.get("row_count") if isinstance(source_data.get("row_count"), int) else 0
    panels = dashboard_config.get("panels") if isinstance(dashboard_config.get("panels"), list) else []

    charts: list[dict] = []
    layout: list[dict] = []
    for index, panel in enumerate(panels):
        if not isinstance(panel, dict):
            continue
        chart_id = str(panel.get("id") or panel.get("node_id") or f"chart_{index + 1}")
        charts.append({
            "id": chart_id,
            "type": _chart_type(panel.get("type")),
            "title": str(panel.get("title") or f"Chart {index + 1}"),
            "library": "deprecated",
            "echartsOption": None,
            # Mobile cannot run the web ECharts bridge directly. Keep the
            # original dashboard panel payload so the native app can render the
            # same chart card with React Native SVG instead of showing a
            # placeholder.
            "legacyPanel": panel,
            "datasetMeta": {
                "sourceNodeId": str(panel.get("node_id") or ""),
                "columns": _column_names(columns),
                "rowCount": row_count,
            },
        })
        raw_layout = panel.get("layout") if isinstance(panel.get("layout"), dict) else {}
        layout.append({
            "chartId": chart_id,
            "x": _grid_number(raw_layout.get("x"), (index % 2) * 6),
            "y": _grid_number(raw_layout.get("y"), (index // 2) * 4),
            "w": _grid_number(raw_layout.get("w"), 6),
            "h": _grid_number(raw_layout.get("h"), 4),
        })

    filters = []
    for item in dashboard_config.get("filters") or []:
        if not isinstance(item, dict):
            continue
        filters.append({
            "column": str(item.get("column") or ""),
            "kind": _filter_kind(item.get("kind") or item.get("type")),
            "label": str(item.get("label") or item.get("column") or "Filter"),
        })

    return {
        "title": str(dashboard_config.get("title") or "Dashboard"),
        "language": "tr" if str(dashboard_config.get("language") or "").lower() == "tr" else "en",
        "layout": layout,
        "charts": charts,
        "filters": filters,
        "datasetMeta": {
            "sourceNodeId": "",
            "columns": _column_names(columns),
            "rowCount": row_count,
        },
        "schemaVersion": 1,
        "generatedAt": str(dashboard_config.get("generated_at") or ""),
    }


@router.get("/")
async def list_dashboards(
    workspace_id: str | None = Query(default=None),
    project_id: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
    supabase=Depends(get_supabase),
):
    """Return successful executions that contain a dashboard node output."""
    try:
        query = supabase.table("workflow_executions").select("id, workflow_id, created_at, status, workspace_id, project_id")
        if workspace_id:
            workspace_id, _ = require_workspace_member(supabase, user, workspace_id)
            query = query.eq("workspace_id", workspace_id)
            if project_id:
                query = query.eq("project_id", project_id)
        else:
            query = query.eq("user_id", user["id"])
        exec_result = query.eq("status", "success").order("created_at", desc=True).limit(DASHBOARD_LIST_LIMIT).execute()
    except HTTPException as exc:
        if not is_workspace_not_ready(exc):
            raise
        exec_result = (
            supabase.table("workflow_executions")
            .select("id, workflow_id, created_at, status")
            .eq("user_id", user["id"])
            .eq("status", "success")
            .order("created_at", desc=True)
            .limit(DASHBOARD_LIST_LIMIT)
            .execute()
        )
    executions = exec_result.data or []
    if not executions:
        return []

    exec_ids = [e["id"] for e in executions]

    # Build a quick lookup: exec_id → (workflow_id, created_at)
    exec_map = {e["id"]: e for e in executions}

    node_result = _dashboard_node_outputs_for_executions(supabase, exec_ids)
    node_rows = node_result.data or []

    # Find executions that have a dashboard_config in any node output
    dashboard_exec_ids: dict[str, dict] = {}
    for row in node_rows:
        exec_id = row["execution_id"]
        if exec_id in dashboard_exec_ids:
            continue  # already found one for this execution
        output = row.get("output_json") or {}
        dc = output.get("dashboard_config")
        if dc and isinstance(dc, dict) and dc.get("panels"):
            dashboard_exec_ids[exec_id] = dc

    if not dashboard_exec_ids:
        return []

    wf_map = _workflow_name_map(supabase, {str(exec_map[eid]["workflow_id"]) for eid in dashboard_exec_ids})

    items = []
    for exec_id, dc in dashboard_exec_ids.items():
        ex = exec_map[exec_id]
        wf_id = ex["workflow_id"]
        items.append({
            "execution_id": exec_id,
            "workflow_id": wf_id,
            "workflow_name": wf_map.get(wf_id, "Untitled"),
            "workspace_id": ex.get("workspace_id"),
            "project_id": ex.get("project_id"),
            "title": dc.get("title", "Dashboard"),
            "panel_count": len(dc.get("panels", [])),
            "created_at": ex["created_at"],
        })

    # Sort by created_at descending
    items.sort(key=lambda x: x["created_at"], reverse=True)
    return items


@router.get("/shared-with-me")
async def shared_with_me(
    user: dict = Depends(get_current_user),
    supabase=Depends(get_supabase),
    authorization: str | None = Header(default=None),
):
    # If DEV_MODE and user is the fixed dev user, try to decode Authorization header to
    # derive the real email used in the synthetic token so shared-with-me works locally.
    if (user.get("email") == "dev@localhost") and authorization and authorization.lower().startswith("bearer "):
        try:
            token = authorization.split(" ", 1)[1].strip()
            parts = token.split('.')
            if len(parts) >= 2:
                payload_b64 = parts[1]
                padding = '=' * (-len(payload_b64) % 4)
                raw = base64.urlsafe_b64decode((payload_b64 + padding).encode('utf-8'))
                payload = json.loads(raw.decode('utf-8')) or {}
                if payload.get('email'):
                    user = {"id": payload.get('sub') or user.get('id'), "email": payload.get('email')}
        except Exception:
            pass

    shares = list_active_content_shares_for_current_user(supabase, user, "dashboard")
    if not shares:
        return []

    seen: set[str] = set()
    result: list[dict] = []
    for share in shares:
        execution_id = str(share.get("resource_id") or "")
        if not execution_id or execution_id in seen:
            continue
        seen.add(execution_id)

        exec_row = supabase.table("workflow_executions").select("*").eq("id", execution_id).single().execute().data
        if not exec_row:
            continue
        dashboard_config = _dashboard_config_for_execution(supabase, execution_id)
        if not dashboard_config:
            continue

        wf_row = supabase.table("workflows").select("name").eq("id", exec_row.get("workflow_id")).single().execute().data or {}
        result.append({
            "share_id": share.get("id"),
            "execution_id": execution_id,
            "title": dashboard_config.get("title", "Dashboard"),
            "owner": exec_row.get("user_id"),
            "permission": share.get("permission", "view"),
            "expires_at": share.get("expires_at"),
            "created_at": share.get("created_at") or exec_row.get("created_at"),
            "panel_count": len(dashboard_config.get("panels", [])),
            "workflow_name": wf_row.get("name", "Untitled"),
        })

    result.sort(key=lambda item: item["created_at"], reverse=True)
    return result


@router.get("/{execution_id}")
async def get_dashboard(
    execution_id: str,
    user: dict = Depends(get_current_user),
    supabase=Depends(get_supabase),
):
    exec_row = _get_dashboard_execution(supabase, execution_id)
    _require_dashboard_access(supabase, user, exec_row, "view")
    dashboard_config = _dashboard_config_for_execution(supabase, execution_id)
    if not dashboard_config:
        raise HTTPException(404, "Dashboard not found")
    return _dashboard_definition(dashboard_config)


@router.post("/{execution_id}/shares")
async def share_dashboard(
    execution_id: str,
    payload: dict,
    user: dict = Depends(get_current_user),
    supabase=Depends(get_supabase),
):
    exec_row = _get_dashboard_execution(supabase, execution_id)
    if not _dashboard_config_for_execution(supabase, execution_id):
        raise HTTPException(404, "Dashboard not found")
    return create_content_share(supabase, user, "dashboard", execution_id, exec_row.get("user_id", ""), payload)


@router.delete("/{execution_id}/shares/{share_id}")
async def revoke_dashboard_share(
    execution_id: str,
    share_id: str,
    user: dict = Depends(get_current_user),
    supabase=Depends(get_supabase),
):
    exec_row = _get_dashboard_execution(supabase, execution_id)
    delete_content_share(supabase, user, "dashboard", execution_id, exec_row.get("user_id", ""), share_id)
    return {"deleted": True}
