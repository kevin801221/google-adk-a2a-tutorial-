"""Orchestrator 的 JSON 解析輔助函式測試（不打網路）。"""
from app.orchestrator import _extract_text_from_response, _safe_json


def test_extract_text_from_task_status_message():
    data = {
        "result": {
            "status": {
                "message": {
                    "parts": [{"kind": "text", "text": "hello"}]
                }
            }
        }
    }
    assert _extract_text_from_response(data) == "hello"


def test_extract_text_from_artifacts():
    data = {
        "result": {
            "artifacts": [
                {"parts": [{"kind": "text", "text": "result-text"}]}
            ]
        }
    }
    assert _extract_text_from_response(data) == "result-text"


def test_safe_json_parses_plain_json():
    assert _safe_json('{"a": 1}') == {"a": 1}


def test_safe_json_strips_markdown_fence():
    text = "```json\n{\"a\": 1}\n```"
    assert _safe_json(text) == {"a": 1}


def test_safe_json_extracts_nested_object():
    text = '前置文字\n{"a": {"b": 2}, "c": 3}\n後置文字'
    assert _safe_json(text) == {"a": {"b": 2}, "c": 3}


def test_safe_json_falls_back_to_raw():
    text = "完全不是 JSON"
    assert _safe_json(text) == {"raw": text}
