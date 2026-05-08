"""/api/data/* — yfinance 資料代理（給前端畫 K 線用）。"""
from __future__ import annotations

import yfinance as yf
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/data", tags=["data"])


@router.get("/quote/{ticker}")
def get_quote(ticker: str) -> dict:
    info = yf.Ticker(ticker).info
    current = info.get("currentPrice", 0)
    previous = info.get("previousClose", 0) or 1
    return {
        "ticker": ticker,
        "name": info.get("longName", ticker),
        "price": current,
        "change": current - previous,
        "change_pct": (current - previous) / previous * 100 if previous else 0,
        "volume": info.get("volume", 0),
    }


@router.get("/history/{ticker}")
def get_history(ticker: str, period: str = "3mo") -> dict:
    hist = yf.Ticker(ticker).history(period=period)
    if hist.empty:
        raise HTTPException(404, f"找不到 {ticker} 的歷史資料")
    return {
        "ticker": ticker,
        "period": period,
        "dates": hist.index.strftime("%Y-%m-%d").tolist(),
        "open": [float(x) for x in hist["Open"].tolist()],
        "high": [float(x) for x in hist["High"].tolist()],
        "low": [float(x) for x in hist["Low"].tolist()],
        "close": [float(x) for x in hist["Close"].tolist()],
        "volume": [float(x) for x in hist["Volume"].tolist()],
    }
