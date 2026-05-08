# Phase 4：用 LangGraph 建構 Trading Strategist Agent

> ⏱ 約 40 分鐘  
> 🎯 學會 LangGraph 的「state + node + edge」模型，建一個三段式交易策略 Agent

## 4.1 為什麼需要 LangGraph？ADK 不夠用嗎？

ADK 的 LlmAgent 是「黑盒子」：你給 prompt + tools，Gemini 自己決定要 call 什麼、call 幾次、怎麼整合。

但有時候你想要**明確的步驟**：
```
1. 計算技術指標（純 Python，不需要 LLM）
2. 用 LLM 分析指標 → 產生交易策略
3. 用 LLM 審查策略 → 產生風險評估
```

每個步驟都要照順序、傳遞特定資料。這時 **LangGraph 的 StateGraph** 就好用：你**畫出 flow**，每個節點是一個函式。

## 4.2 LangGraph 三件事

```
┌──────────────────────────────────────┐
│  State（共享資料）                    │
│  ── TypedDict 定義欄位                 │
│  ── 每個 node 可以讀寫                 │
└──────────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────────┐
│  Node（節點 = 一個函式）               │
│  ── input: state                     │
│  ── output: 部分更新的 state          │
└──────────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────────┐
│  Edge（邊 = 流程連線）                 │
│  ── add_edge(from, to)               │
└──────────────────────────────────────┘
```

「畫個流程圖，每個方框是函式，箭頭是資料流。」

## 4.3 安裝 LangGraph

```bash
uv add langgraph langchain-google-genai langchain-core
```

## 4.4 寫純 Python 的技術指標計算

第一個節點用不到 LLM，純 pandas 計算：

```python
# app/agents/trading_strategist/indicators.py

import yfinance as yf

def calculate_indicators(ticker: str, period: str = "6mo") -> dict:
    """計算 MA / RSI / MACD / 布林帶。"""
    df = yf.Ticker(ticker).history(period=period)

    # 移動平均線
    df["MA20"] = df["Close"].rolling(window=20).mean()
    df["MA50"] = df["Close"].rolling(window=50).mean()

    # RSI
    delta = df["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))

    # MACD
    exp1 = df["Close"].ewm(span=12, adjust=False).mean()
    exp2 = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"] = exp1 - exp2
    df["Signal_Line"] = df["MACD"].ewm(span=9, adjust=False).mean()

    # 布林帶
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
        "ma_trend": "BULLISH" if latest["MA20"] > latest["MA50"] else "BEARISH",
        # ...
    }
```

> 💡 這部分**不需要 LLM**，可以單獨測試：  
> `python -c "from app.agents.trading_strategist.indicators import calculate_indicators; print(calculate_indicators('TSM'))"`

## 4.5 定義 State

```python
from typing import TypedDict

class StrategistState(TypedDict, total=False):
    ticker: str          # 股票代碼
    indicators: dict     # 技術指標（Node 1 產生）
    strategy: dict       # 交易策略（Node 2 產生）
    risk: dict           # 風險評估（Node 3 產生）
```

`total=False` 表示**所有欄位都是選填**，方便節點只更新部分欄位。

## 4.6 寫三個節點

### Node 1：計算指標（不用 LLM）

```python
def _node_compute_indicators(state: StrategistState) -> StrategistState:
    ticker = state.get("ticker", "TSM")
    return {
        "ticker": ticker,
        "indicators": calculate_indicators(ticker),
    }
```

### Node 2：用 LLM 分析策略

```python
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
import json, re

def _llm():
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash")

def _node_analyze_strategy(state: StrategistState) -> StrategistState:
    response = _llm().invoke([
        SystemMessage(content="你是量化交易策略師。基於技術指標輸出 JSON：signal、entry_price、..."),
        HumanMessage(content=f"指標：{json.dumps(state['indicators'])}"),
    ])
    return {"strategy": _parse_json(response.content)}

def _parse_json(text: str) -> dict:
    """從 LLM 回應中抽出 JSON。"""
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return {"raw": text}
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return {"raw": text}
```

### Node 3：風險評估

```python
def _node_assess_risk(state: StrategistState) -> StrategistState:
    response = _llm().invoke([
        SystemMessage(content="你是風險管理專家。審查策略後輸出：risk_level、position_size_pct、..."),
        HumanMessage(content=(
            f"指標：{json.dumps(state['indicators'])}\n"
            f"策略：{json.dumps(state['strategy'])}"
        )),
    ])
    return {"risk": _parse_json(response.content)}
```

## 4.7 把節點串成 Graph

```python
from langgraph.graph import StateGraph, START, END

def build_trading_strategist_graph():
    graph = StateGraph(StrategistState)

    # 註冊節點
    graph.add_node("compute_indicators", _node_compute_indicators)
    graph.add_node("analyze_strategy", _node_analyze_strategy)
    graph.add_node("assess_risk", _node_assess_risk)

    # 連線
    graph.add_edge(START, "compute_indicators")
    graph.add_edge("compute_indicators", "analyze_strategy")
    graph.add_edge("analyze_strategy", "assess_risk")
    graph.add_edge("assess_risk", END)

    return graph.compile()
```

完整版見 [`app/agents/trading_strategist/graph.py`](../app/agents/trading_strategist/graph.py)。

## 4.8 跑跑看

```python
import asyncio

async def test():
    graph = build_trading_strategist_graph()
    result = await graph.ainvoke({"ticker": "TSM"})
    print("指標:", result["indicators"]["ma_trend"])
    print("訊號:", result["strategy"]["signal"])
    print("風險:", result["risk"]["risk_level"])

asyncio.run(test())
```

預期：
```
指標: BULLISH
訊號: BUY
風險: MEDIUM
```

## 4.9 LangGraph vs ADK 怎麼選？

| 場景 | 用什麼 |
|---|---|
| LLM 自由決定 call 什麼 tool、call 幾次 | **ADK LlmAgent** |
| 流程明確、每步都需要特定處理 | **LangGraph StateGraph** |
| 需要條件分支（IF state.x THEN node_a ELSE node_b） | **LangGraph**（`add_conditional_edges`） |
| 需要 multi-agent 階層委派 | **ADK**（A2A / Sub-agent） |
| 需要 retry / human-in-the-loop / 中斷恢復 | **LangGraph**（內建 checkpointer） |

**本專案故意用兩種**：Market Analyst 用 ADK 展示「LLM 自由發揮」；Trading Strategist 用 LangGraph 展示「明確流程控制」。

## 4.10 Phase 4 驗證

完成這個 Phase 你應該能：

- [ ] 解釋 LangGraph 的 State / Node / Edge
- [ ] 自己寫一個三節點的 graph 並跑出結果
- [ ] 知道什麼情境用 LangGraph，什麼情境用 ADK

```bash
# 測試 graph
uv run python -c "
import asyncio
from app.agents.trading_strategist.graph import build_trading_strategist_graph

async def test():
    g = build_trading_strategist_graph()
    r = await g.ainvoke({'ticker': 'TSM'})
    print('signal:', r.get('strategy', {}).get('signal'))
    print('risk:', r.get('risk', {}).get('risk_level'))

asyncio.run(test())
"
```

## 為什麼這一步重要？

兩個 Agent 用兩個框架是刻意的——這樣下個 Phase 學 A2A 時，你會親眼看到「**A2A 不綁定特定框架**」。同一個協定可以連接 ADK、LangGraph、CrewAI、AutoGen…

---

**下一步**：[`05-A2A-協定.md`](./05-A2A-協定.md) — 兩個 Agent 怎麼透過 HTTP 對話
