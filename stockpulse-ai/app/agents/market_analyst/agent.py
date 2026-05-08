"""ADK Market Analyst Agent。

System instruction 從 spec/prompts/market_analyst.md 載入，避免 prompt 散落在程式碼中。
"""
from __future__ import annotations

from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from app.agents.market_analyst.tools import (
    get_market_news,
    get_stock_history,
    get_stock_info,
)
from app.config import get_settings

_PROMPT_PATH = Path(__file__).resolve().parents[3] / "spec" / "prompts" / "market_analyst.md"


def _load_instruction() -> str:
    if not _PROMPT_PATH.exists():
        raise FileNotFoundError(f"Prompt 檔案不存在：{_PROMPT_PATH}")
    return _PROMPT_PATH.read_text(encoding="utf-8")


def build_market_analyst_agent() -> LlmAgent:
    settings = get_settings()
    return LlmAgent(
        name="market_analyst",
        model=settings.gemini_model,
        description="股市分析師：基本面分析、健康度評分、風險評估",
        instruction=_load_instruction(),
        tools=[
            FunctionTool(func=get_stock_info),
            FunctionTool(func=get_stock_history),
            FunctionTool(func=get_market_news),
        ],
    )
