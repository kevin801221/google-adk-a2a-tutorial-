"""/api/analyze/{ticker} — 觸發完整 Orchestrator 流程。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.orchestrator import analyze_ticker

router = APIRouter(prefix="/api/analyze", tags=["analyze"])


@router.get("/{ticker}")
async def analyze(ticker: str) -> dict:
    try:
        return await analyze_ticker(ticker.upper())
    except Exception as e:
        raise HTTPException(500, f"分析失敗：{e!s}") from e
