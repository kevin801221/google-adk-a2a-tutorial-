"""Market Analyst 用到的 yfinance 工具函式。

加上 in-memory TTL cache 是為了避免 Cloud Run egress IP 被 Yahoo 限流（429）。
"""
from __future__ import annotations

import time
from typing import Any

import yfinance as yf

_CACHE: dict[tuple[str, str], tuple[float, Any]] = {}
_TTL_SECONDS = 300  # 5 分鐘


def _cache_get(key: tuple[str, str]) -> Any | None:
    if key not in _CACHE:
        return None
    ts, value = _CACHE[key]
    if time.time() - ts > _TTL_SECONDS:
        _CACHE.pop(key, None)
        return None
    return value


def _cache_set(key: tuple[str, str], value: Any) -> None:
    _CACHE[key] = (time.time(), value)


def get_stock_info(ticker: str) -> dict:
    """取得股票即時資訊（價格、市值、PE、殖利率等）。

    Args:
        ticker: 股票代碼，例如 "TSM"、"AAPL"。

    Returns:
        dict 包含 ticker、company_name、current_price、market_cap、pe_ratio 等欄位。
    """
    cached = _cache_get(("info", ticker))
    if cached is not None:
        return cached

    info = yf.Ticker(ticker).info
    result = {
        "ticker": ticker,
        "company_name": info.get("longName", "N/A"),
        "current_price": info.get("currentPrice", 0),
        "previous_close": info.get("previousClose", 0),
        "market_cap": info.get("marketCap", 0),
        "pe_ratio": info.get("trailingPE", 0),
        "dividend_yield": info.get("dividendYield", 0),
        "52_week_high": info.get("fiftyTwoWeekHigh", 0),
        "52_week_low": info.get("fiftyTwoWeekLow", 0),
        "volume": info.get("volume", 0),
        "avg_volume": info.get("averageVolume", 0),
    }
    _cache_set(("info", ticker), result)
    return result


def get_stock_history(ticker: str, period: str = "3mo") -> dict:
    """取得股票歷史價格數據（最多近 30 天作摘要）。

    Args:
        ticker: 股票代碼。
        period: yfinance 期間字串，如 "1mo"、"3mo"、"6mo"、"1y"。

    Returns:
        dict 含 latest_close、period_high、period_low、price_change_pct、prices、dates。
    """
    cached = _cache_get((f"hist:{period}", ticker))
    if cached is not None:
        return cached

    hist = yf.Ticker(ticker).history(period=period)
    if hist.empty:
        return {"ticker": ticker, "error": "no data"}

    result = {
        "ticker": ticker,
        "period": period,
        "data_points": len(hist),
        "latest_close": float(hist["Close"].iloc[-1]),
        "period_high": float(hist["High"].max()),
        "period_low": float(hist["Low"].min()),
        "avg_volume": float(hist["Volume"].mean()),
        "price_change_pct": float(
            (hist["Close"].iloc[-1] - hist["Close"].iloc[0]) / hist["Close"].iloc[0] * 100
        ),
        "prices": [float(x) for x in hist["Close"].tail(30).tolist()],
        "dates": hist.tail(30).index.strftime("%Y-%m-%d").tolist(),
    }
    _cache_set((f"hist:{period}", ticker), result)
    return result


def get_market_news(ticker: str) -> dict:
    """取得股票相關新聞（最多 5 則）。"""
    cached = _cache_get(("news", ticker))
    if cached is not None:
        return cached

    raw_news = yf.Ticker(ticker).news or []
    result = {
        "ticker": ticker,
        "news": [
            {
                "title": n.get("title", ""),
                "publisher": n.get("publisher", ""),
                "link": n.get("link", ""),
                "published": n.get("providerPublishTime", ""),
            }
            for n in raw_news[:5]
        ],
    }
    _cache_set(("news", ticker), result)
    return result
