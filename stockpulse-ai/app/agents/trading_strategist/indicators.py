"""技術指標計算（純 Python，可獨立測試）。"""
from __future__ import annotations

import yfinance as yf


def calculate_indicators(ticker: str, period: str = "6mo") -> dict:
    """計算 MA / RSI / MACD / 布林帶。

    Args:
        ticker: 股票代碼。
        period: 歷史資料期間。

    Returns:
        dict 含當前各項指標數值與訊號（BULLISH/BEARISH/NEUTRAL）。
    """
    df = yf.Ticker(ticker).history(period=period)
    if df.empty:
        return {"ticker": ticker, "error": "no history data"}

    df["MA20"] = df["Close"].rolling(window=20).mean()
    df["MA50"] = df["Close"].rolling(window=50).mean()

    delta = df["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))

    exp1 = df["Close"].ewm(span=12, adjust=False).mean()
    exp2 = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"] = exp1 - exp2
    df["Signal_Line"] = df["MACD"].ewm(span=9, adjust=False).mean()
    df["MACD_Histogram"] = df["MACD"] - df["Signal_Line"]

    df["BB_Middle"] = df["Close"].rolling(window=20).mean()
    bb_std = df["Close"].rolling(window=20).std()
    df["BB_Upper"] = df["BB_Middle"] + (bb_std * 2)
    df["BB_Lower"] = df["BB_Middle"] - (bb_std * 2)

    latest = df.iloc[-1]
    return {
        "ticker": ticker,
        "current_price": float(latest["Close"]),
        "ma20": float(latest["MA20"]),
        "ma50": float(latest["MA50"]),
        "rsi": float(latest["RSI"]),
        "macd": float(latest["MACD"]),
        "macd_signal": float(latest["Signal_Line"]),
        "macd_histogram": float(latest["MACD_Histogram"]),
        "bb_upper": float(latest["BB_Upper"]),
        "bb_middle": float(latest["BB_Middle"]),
        "bb_lower": float(latest["BB_Lower"]),
        "ma_trend": "BULLISH" if latest["MA20"] > latest["MA50"] else "BEARISH",
        "rsi_signal": (
            "OVERBOUGHT"
            if latest["RSI"] > 70
            else "OVERSOLD"
            if latest["RSI"] < 30
            else "NEUTRAL"
        ),
        "macd_signal_type": (
            "BULLISH" if latest["MACD"] > latest["Signal_Line"] else "BEARISH"
        ),
    }
