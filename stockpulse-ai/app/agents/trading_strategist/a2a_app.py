"""把 LangGraph Trading Strategist 包成 A2A Starlette app。

教學重點：和 Market Analyst 不同，這裡示範用 a2a-sdk 「低階」自訂 AgentExecutor
的方式包裝任意框架（LangGraph）。展示 A2A 是框架無關的協定。
"""
from __future__ import annotations

import json

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.apps import A2AStarletteApplication
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill
from a2a.utils import new_agent_text_message
from starlette.applications import Starlette

from app.agents.trading_strategist.graph import run_trading_strategist
from app.config import get_settings


class TradingStrategistExecutor(AgentExecutor):
    """A2A AgentExecutor：把使用者輸入交給 LangGraph，把結果寫回事件佇列。"""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        user_input = context.get_user_input() or ""
        # 從輸入中抽出 ticker（簡化：取最後一個英文字大寫詞）
        ticker = self._extract_ticker(user_input)
        result = await run_trading_strategist(ticker)
        await event_queue.enqueue_event(
            new_agent_text_message(json.dumps(result, ensure_ascii=False))
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        # Phase A 不實作中途取消，直接拋例外讓 a2a-sdk 回 unsupported
        raise NotImplementedError("Trading Strategist 不支援中途取消")

    @staticmethod
    def _extract_ticker(text: str) -> str:
        import re

        m = re.search(r"\b([A-Z]{1,5}(?:\.[A-Z]{1,3})?)\b", text)
        return m.group(1) if m else text.strip().split()[-1].upper()


def _build_agent_card() -> AgentCard:
    settings = get_settings()
    return AgentCard(
        name="StockPulse Trading Strategist",
        description="提供技術指標分析、交易訊號和風險評估（LangGraph 實作）",
        url=f"{settings.a2a_base_url}/a2a/trading-strategist",
        version="1.0.0",
        default_input_modes=["text"],
        default_output_modes=["text"],
        capabilities={"streaming": False, "push_notifications": False},
        skills=[
            AgentSkill(
                id="trading_signal",
                name="Trading Signal",
                description="計算 MA / RSI / MACD / 布林帶並產生 BUY/SELL/HOLD 訊號",
                tags=["trading", "signal", "technical", "risk"],
                examples=["分析 TSM 的交易訊號", "AAPL 該買還是該賣？"],
            ),
        ],
    )


def build_trading_strategist_a2a_app() -> Starlette:
    handler = DefaultRequestHandler(
        agent_executor=TradingStrategistExecutor(),
        task_store=InMemoryTaskStore(),
    )
    return A2AStarletteApplication(
        agent_card=_build_agent_card(),
        http_handler=handler,
    ).build()
