"""FastAPI 主入口。

關鍵：把兩個 A2A Starlette app 用 .mount() 掛在 /a2a/* 子路徑，這樣
Cloud Run 只開一個 port (8080)，但對外仍提供真實 A2A HTTP 端點。
"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.agents.market_analyst import build_market_analyst_a2a_app
from app.agents.trading_strategist import build_trading_strategist_a2a_app
from app.config import get_settings
from app.routers import analyze, data

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("stockpulse")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="StockPulse AI",
        description="股市智慧儀表板 — ADK + LangGraph + A2A on Cloud Run",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # FastAPI 路由
    app.include_router(data.router)
    app.include_router(analyze.router)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "service": "stockpulse-ai"}

    # ---- A2A endpoints (mount as ASGI sub-apps) ----
    logger.info("Mounting A2A apps under /a2a/...")
    app.mount("/a2a/market-analyst", build_market_analyst_a2a_app())
    app.mount("/a2a/trading-strategist", build_trading_strategist_a2a_app())

    # ---- 靜態前端（Vite build 後 copy 到 app/static）----
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists() and any(static_dir.iterdir()):
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    else:
        logger.warning("static/ 目錄不存在或為空，跳過前端 mount。")

    return app


app = create_app()
