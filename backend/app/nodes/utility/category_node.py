from typing import Any, Dict, List

from app.nodes.base import BaseNodeProcessor


class CategoryNodeProcessor(BaseNodeProcessor):
    """
    Composite workflow node.

    A category node keeps the canvas visually simple while executing one or
    more selected existing node processors in order. Existing single-purpose
    nodes remain supported; this processor only handles the new category-node
    workflow shape.
    """

    input_schema = {}
    output_schema = {
        "dataframe": "DataFrame",
        "statistics": "dict",
        "missing_summary": "dict",
        "duplicate_summary": "dict",
        "column_types": "dict",
        "anomaly_summary": "dict",
        "correlation_matrix": "dict",
        "distributions": "dict",
        "chart_panel": "dict",
        "chart_panels": "list",
        "category_summary": "dict",
        "category_errors": "list",
    }

    def execute(self, inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        from app.core.node_registry import NODE_REGISTRY

        operations = _normalise_operations(config.get("operations"))
        if not operations:
            return {**inputs, "category_summary": {"operation_count": 0, "operations": []}}

        current: Dict[str, Any] = dict(inputs)
        chart_panels: List[Dict[str, Any]] = []
        executed: List[str] = []
        errors: List[Dict[str, str]] = []

        for operation in operations:
            node_type = str(operation.get("type") or "").strip()
            if not node_type or node_type == "category_node":
                continue

            processor = NODE_REGISTRY.get(node_type)
            if processor is None:
                errors.append({"operation": node_type, "error": f"No processor registered for category operation '{node_type}'"})
                continue

            op_config = dict(operation.get("config") or {})
            op_config.update(_shared_config(config))
            try:
                output = processor.execute(current, op_config)
            except Exception as exc:
                errors.append({"operation": node_type, "error": f"{type(exc).__name__}: {exc}"})
                continue
            if not isinstance(output, dict):
                output = {}

            panel = output.get("chart_panel")
            if isinstance(panel, dict):
                chart_panels.append(panel)
            panels = output.get("chart_panels")
            if isinstance(panels, list):
                chart_panels.extend([item for item in panels if isinstance(item, dict)])

            current.update(output)
            executed.append(node_type)

        if chart_panels:
            current["chart_panel"] = chart_panels[-1]
            current["chart_panels"] = chart_panels

        current["category_summary"] = {
            "operation_count": len(executed),
            "operations": executed,
            "category": config.get("node_category") or config.get("category"),
            "error_count": len(errors),
        }
        if errors:
            current["category_errors"] = errors
        return current


def _normalise_operations(raw: Any) -> List[Dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    operations: List[Dict[str, Any]] = []
    for item in raw:
        if isinstance(item, str):
            operations.append({"type": item, "config": {}})
        elif isinstance(item, dict) and item.get("type"):
            operations.append(item)
    return operations


def _shared_config(config: Dict[str, Any]) -> Dict[str, Any]:
    excluded = {"operations", "node_category", "category"}
    return {key: value for key, value in config.items() if key not in excluded}
