# Phase 3：用 ADK 建構 Market Analyst Agent

> ⏱ 約 40 分鐘  
> 🎯 從零理解 ADK 的核心觀念，建出第一個會「呼叫工具 → 寫 JSON 報告」的 Agent

## 3.1 ADK 核心三件事

ADK = Agent Development Kit，Google 官方的 Agent 框架。

學會 ADK 只要懂三個概念：

```
┌─────────────────────────────────────────┐
│   Agent（角色）                          │
│   ├─ name        誰                      │
│   ├─ model       用哪個 LLM              │
│   ├─ instruction 你的工作是什麼          │
│   └─ tools       可以用什麼工具          │
└─────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────────────────────┐
│   Session（記憶）                         │
│   保存對話歷史 + state                   │
└─────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────────────────────┐
│   Runner（引擎）                          │
│   把 Agent + Session 串起來實際跑         │
└─────────────────────────────────────────┘
```

「就是讓 LLM 知道自己叫什麼、能做什麼、記得跟誰聊過。」

## 3.2 安裝 ADK

```bash
# 用 uv 管套件（推薦）
uv add google-adk a2a-sdk
```

> 為什麼鎖 `a2a-sdk`：ADK 1.32 只支援 a2a-sdk 0.3.x，但 PyPI 已出到 1.0+（API 全改）。
> 本專案 `pyproject.toml` 已經幫你 pin 好。

## 3.3 寫第一個工具（Tool）

工具 = Agent 可以呼叫的 Python 函式。

ADK 的設計哲學：**docstring 就是規格**。LLM 透過讀 docstring 決定何時呼叫這個工具。

```python
# app/agents/market_analyst/tools.py

import yfinance as yf

def get_stock_info(ticker: str) -> dict:
    """取得股票即時資訊（價格、市值、PE、殖利率等）。

    Args:
        ticker: 股票代碼，例如 "TSM"、"AAPL"。

    Returns:
        dict 包含 ticker、company_name、current_price、
        market_cap、pe_ratio 等欄位。
    """
    info = yf.Ticker(ticker).info
    return {
        "ticker": ticker,
        "company_name": info.get("longName", "N/A"),
        "current_price": info.get("currentPrice", 0),
        "market_cap": info.get("marketCap", 0),
        "pe_ratio": info.get("trailingPE", 0),
        # ...
    }
```

> 💡 **重要：Type Hints + Docstring 不是裝飾**  
> ADK 把 type hints 轉成 JSON Schema 給 LLM，docstring 變成工具描述。寫得越清楚，LLM 用得越準。

### 多寫兩個工具

```python
def get_stock_history(ticker: str, period: str = "3mo") -> dict:
    """取得股票歷史價格數據。"""
    # ...

def get_market_news(ticker: str) -> dict:
    """取得股票相關新聞（最多 5 則）。"""
    # ...
```

完整版見 [`app/agents/market_analyst/tools.py`](../app/agents/market_analyst/tools.py)。

### 加 Cache（避免被 Yahoo 限流）

Yahoo 對雲端 IP 段有 rate limit，部署到 Cloud Run 後沒 cache 會 429。

```python
import time

_CACHE: dict = {}
_TTL = 300  # 5 分鐘

def get_stock_info(ticker: str) -> dict:
    cached = _CACHE.get(ticker)
    if cached and time.time() - cached[0] < _TTL:
        return cached[1]
    # ... 抓資料
    _CACHE[ticker] = (time.time(), result)
    return result
```

## 3.4 建立 Agent

```python
# app/agents/market_analyst/agent.py

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from app.agents.market_analyst.tools import (
    get_stock_info,
    get_stock_history,
    get_market_news,
)

def build_market_analyst_agent() -> LlmAgent:
    return LlmAgent(
        name="market_analyst",
        model="gemini-2.5-flash",
        description="股市分析師：基本面分析、健康度評分、風險評估",
        instruction=open("spec/prompts/market_analyst.md").read(),
        tools=[
            FunctionTool(func=get_stock_info),
            FunctionTool(func=get_stock_history),
            FunctionTool(func=get_market_news),
        ],
    )
```

四個重點：

1. **`name`**：給 Agent 取名字（之後 logging / debugging 會用到）
2. **`model`**：用哪個 Gemini 模型。`gemini-2.5-flash` 又快又便宜
3. **`instruction`**：System Instruction，從 Phase 1 驗證好的 prompt 載入
4. **`tools`**：列出可用的工具，用 `FunctionTool(func=...)` 包 Python 函式

## 3.5 跑跑看

```python
import asyncio
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

async def test():
    agent = build_market_analyst_agent()
    session_service = InMemorySessionService()
    runner = Runner(
        app_name="test",
        agent=agent,
        session_service=session_service,
    )

    session = await session_service.create_session(
        app_name="test",
        user_id="user1",
    )

    async for event in runner.run_async(
        user_id="user1",
        session_id=session.id,
        new_message=Content(
            parts=[Part(text="請分析 TSM 股票")],
            role="user",
        ),
    ):
        if event.is_final_response():
            print(event.content.parts[0].text)

asyncio.run(test())
```

預期輸出（JSON 格式）：

```json
{
  "ticker": "TSM",
  "company_name": "Taiwan Semiconductor Manufacturing Company Limited",
  "market_summary": "TSM 近期股價穩定上漲...",
  "health_score": 8,
  "risk_level": "MEDIUM",
  "fundamentals": { "pe_ratio": 28.5, "dividend_yield": 0.013 },
  "risk_factors": ["..."],
  "recommendation": "..."
}
```

## 3.6 ADK 工作流程實際發生了什麼？

當你呼叫 `runner.run_async()`：

```
1. ADK 把 instruction + 工具 schema 一起丟給 Gemini
2. Gemini 看到「請分析 TSM」決定要先呼叫 get_stock_info
3. ADK 呼叫真的 Python 函式 get_stock_info("TSM")
4. 結果丟回 Gemini
5. Gemini 可能再呼叫 get_stock_history 跟 get_market_news
6. 三個工具結果都有了，Gemini 整合輸出 JSON
```

整個過程 ADK 都在背後幫你處理，你只要寫工具函式。

## 3.7 進階：ParallelAgent + SequentialAgent（選讀）

ADK 也支援組合多個 Agent：

```python
from google.adk.agents import ParallelAgent, SequentialAgent

# 同時跑三個收集 agent（節省時間）
data_collector = ParallelAgent(
    name="data_collector",
    sub_agents=[price_fetcher, history_fetcher, news_fetcher],
)

# 先收集 → 再分析（順序執行）
market_analyst = SequentialAgent(
    name="market_analyst",
    sub_agents=[data_collector, analyst],
)
```

本專案用單一 LlmAgent 就夠了（讓 Gemini 自己決定呼叫順序），更複雜的 workflow 可以用這些。

## 3.8 Phase 3 驗證

完成這個 Phase 你應該能：

- [ ] 解釋 Agent / Tool / Session / Runner 各是什麼
- [ ] 寫一個 Python 函式並用 `FunctionTool` 包成工具
- [ ] 建出一個會 call tool 的 LlmAgent
- [ ] 跑出來的回應是合法的 JSON

```bash
# 在專案目錄執行測試
uv run python -c "
import asyncio
from app.agents.market_analyst import build_market_analyst_agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

async def test():
    agent = build_market_analyst_agent()
    svc = InMemorySessionService()
    runner = Runner(app_name='t', agent=agent, session_service=svc)
    s = await svc.create_session(app_name='t', user_id='u')
    async for ev in runner.run_async(
        user_id='u', session_id=s.id,
        new_message=Content(parts=[Part(text='分析 TSM')], role='user')):
        if ev.is_final_response():
            print(ev.content.parts[0].text[:200])

asyncio.run(test())
"
```

## 為什麼這一步重要？

ADK 是你接下來所有 Agent 的**模型**。這個 Phase 學會了 LlmAgent + FunctionTool，後面再看任何 ADK 範例都認得元件。

---

**下一步**：[`04-LangGraph-Agent.md`](./04-LangGraph-Agent.md) — 用不同框架寫第二個 Agent
