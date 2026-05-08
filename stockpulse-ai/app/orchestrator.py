"""Orchestrator：協調兩個 A2A Agent 的呼叫。

故意走 HTTP（即使在同容器 loopback），保留未來拆服務時程式碼零修改的彈性。
"""
from __future__ import annotations

import json
import uuid
from typing import Any

import httpx

from app.config import get_settings


class A2AClient:
    """最薄的 A2A JSON-RPC 客戶端：只負責送 message/send 並把純文字結果取回。"""

    def __init__(self, base_url: str, timeout: float = 120.0) -> None:
        # A2A JSON-RPC endpoint 在 mount root（必須保留 trailing slash 避免 307）
        self._base_url = base_url if base_url.endswith("/") else base_url + "/"
        self._timeout = timeout

    async def send(self, prompt: str) -> str:
        payload = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "message/send",
            "params": {
                "message": {
                    "role": "user",
                    "parts": [{"kind": "text", "text": prompt}],
                    "messageId": str(uuid.uuid4()),
                }
            },
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            r = await client.post(self._base_url, json=payload)
            r.raise_for_status()
            data = r.json()

        return _extract_text_from_response(data)


def _extract_text_from_response(data: dict) -> str:
    """從 A2A JSON-RPC 回應中取出第一段文字內容。"""
    result = data.get("result") or {}
    # 可能是 Task 物件或 Message
    if isinstance(result, dict):
        # Task：在 status.message.parts 或 artifacts[0].parts 找文字
        status = result.get("status") or {}
        msg = status.get("message") or result
        for part in msg.get("parts", []) or []:
            if part.get("kind") == "text" and part.get("text"):
                return part["text"]
        for artifact in result.get("artifacts", []) or []:
            for part in artifact.get("parts", []) or []:
                if part.get("kind") == "text" and part.get("text"):
                    return part["text"]
    return json.dumps(data, ensure_ascii=False)


async def analyze_ticker(ticker: str) -> dict[str, Any]:
    """主流程：先呼叫 Market Analyst，再呼叫 Trading Strategist，整合結果。"""
    settings = get_settings()
    # 注意：A2A JSON-RPC endpoint 在 mount 的根目錄（必須帶 trailing slash 避開 307）
    market_client = A2AClient(f"{settings.a2a_base_url}/a2a/market-analyst/")
    strategist_client = A2AClient(f"{settings.a2a_base_url}/a2a/trading-strategist/")

    market_text = await market_client.send(f"請分析股票 {ticker} 並輸出 JSON。")
    strategy_text = await strategist_client.send(f"請分析股票 {ticker} 的交易訊號。")

    return {
        "ticker": ticker,
        "market_analysis": _safe_json(market_text),
        "trading_strategy": _safe_json(strategy_text),
    }


def _safe_json(text: str) -> Any:
    """LLM 回應可能含 markdown 包裹，逐步剝層直到能 parse 為 JSON。"""
    import re

    if not isinstance(text, str):
        return text
    s = text.strip()

    # 1) 直接 parse
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass

    # 2) 剝 markdown code fence ```json ... ```
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```\s*$", s, re.DOTALL)
    if fence:
        try:
            return json.loads(fence.group(1))
        except json.JSONDecodeError:
            pass

    # 3) 抽出第一個完整的 {...} 區塊（用括號計數，比 regex 穩）
    start = s.find("{")
    if start >= 0:
        depth = 0
        for i, ch in enumerate(s[start:], start=start):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = s[start : i + 1]
                    try:
                        return json.loads(candidate)
                    except json.JSONDecodeError:
                        break

    return {"raw": s}
