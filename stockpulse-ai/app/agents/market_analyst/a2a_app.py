"""把 ADK Market Analyst agent 包成 A2A Starlette app。

注意：ADK 的 `to_a2a()` helper 把路由註冊放在 lifespan startup，
但 FastAPI `.mount()` 不會觸發 sub-app 的 lifespan，會導致路由消失。
所以這裡直接用 a2a-sdk 的 `A2AStarletteApplication.build()` 同步註冊路由，
並手動建 Runner + A2aAgentExecutor，與 to_a2a() 內部做的事一樣，但對 mount 友善。
"""
from __future__ import annotations

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryPushNotificationConfigStore, InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill
from google.adk.a2a.executor.a2a_agent_executor import A2aAgentExecutor
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
from google.adk.auth.credential_service.in_memory_credential_service import (
    InMemoryCredentialService,
)
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from starlette.applications import Starlette

from app.agents.market_analyst.agent import build_market_analyst_agent
from app.config import get_settings


def _build_agent_card() -> AgentCard:
    settings = get_settings()
    return AgentCard(
        name="StockPulse Market Analyst",
        description="提供即時股市分析、基本面評估、健康度評分（ADK 實作）",
        url=f"{settings.a2a_base_url}/a2a/market-analyst",
        version="1.0.0",
        default_input_modes=["text"],
        default_output_modes=["text"],
        capabilities={"streaming": False, "push_notifications": False},
        skills=[
            AgentSkill(
                id="stock_analysis",
                name="Stock Analysis",
                description="分析指定股票的基本面、市場表現和新聞",
                tags=["stock", "analysis", "fundamental"],
                examples=["分析 TSM 的基本面", "AAPL 健康度如何？"],
            ),
        ],
    )


def build_market_analyst_a2a_app() -> Starlette:
    """回傳 mounted 用的 Starlette ASGI app（路由同步註冊好）。"""
    agent = build_market_analyst_agent()
    runner = Runner(
        app_name=agent.name or "market_analyst",
        agent=agent,
        artifact_service=InMemoryArtifactService(),
        session_service=InMemorySessionService(),
        memory_service=InMemoryMemoryService(),
        credential_service=InMemoryCredentialService(),
    )
    handler = DefaultRequestHandler(
        agent_executor=A2aAgentExecutor(runner=runner),
        task_store=InMemoryTaskStore(),
        push_config_store=InMemoryPushNotificationConfigStore(),
    )
    return A2AStarletteApplication(
        agent_card=_build_agent_card(),
        http_handler=handler,
    ).build()
