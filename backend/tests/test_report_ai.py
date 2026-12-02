from unittest.mock import Mock

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import reports
from app.dependencies import get_current_user, get_supabase
from app.services import ai_text


@pytest.mark.parametrize(("key", "provider_result", "expected"), [
    ("", None, 503),
    ("synthetic-key", {"error": {"message": "internal details"}}, 502),
    ("synthetic-key", {"choices": [{"message": {"content": "   "}}]}, 502),
    ("synthetic-key", {"choices": [{"message": {"content": "  Summary  "}}]}, 200),
])
def test_report_insights_only_save_success(monkeypatch, key, provider_result, expected):
    monkeypatch.setattr(ai_text.settings, "DEEPSEEK_API_KEY", key)
    provider_status = 401 if provider_result and "error" in provider_result else 200
    request = httpx.Request("POST", "https://api.deepseek.com/chat/completions")
    post = Mock(return_value=httpx.Response(provider_status, json=provider_result, request=request))
    monkeypatch.setattr(ai_text.httpx, "post", post)

    report = {"sections": [
        {"section_type": "statistics", "data": {"sales": {"mean": 12, "std": None}}},
        {"section_type": "ai_insights", "content": "Previous summary"},
    ]}
    monkeypatch.setattr(reports, "_get_report", lambda *_: {"report_data": report})
    database = Mock()
    app = FastAPI()
    app.include_router(reports.router)
    app.dependency_overrides[get_current_user] = lambda: {"id": "test-user"}
    app.dependency_overrides[get_supabase] = lambda: database

    result = TestClient(app).post("/fixture-report/ai-insights", json={
        "language": "tr", "provider": "gemini", "api_key": "ignore-client-key",
    })

    assert result.status_code == expected
    if not key:
        post.assert_not_called()
    else:
        args, kwargs = post.call_args
        assert args == ("https://api.deepseek.com/chat/completions",)
        assert kwargs["json"]["model"] == "deepseek-flash"
        assert kwargs["headers"]["Authorization"] == f"Bearer {key}"
        assert "mean=12.000, std=N/A" in kwargs["json"]["messages"][1]["content"]
    if expected == 200:
        assert result.json() == {"insights": "Summary"}
        update = database.table.return_value.update.call_args.args[0]
        assert [s.get("content") for s in update["report_data"]["sections"]] == [None, "Summary"]
    else:
        database.table.assert_not_called()
        assert "internal details" not in result.text
