# Phase 6：FastAPI 後端 + React 前端

> ⏱ 約 40 分鐘  
> 🎯 把兩個 Agent 包成完整的 Web 服務，加上前端 Dashboard

## 6.1 整體架構

```
┌─────── FastAPI app (uvicorn :8080) ───────────────┐
│                                                    │
│  /                          靜態前端（React）       │
│  /api/data/*                yfinance 資料代理       │
│  /api/analyze/{ticker}      ★ 主流程入口             │
│  /a2a/market-analyst/*      ADK Agent (mounted)    │
│  /a2a/trading-strategist/*  LangGraph (mounted)    │
│                                                    │
└───────────────────────────────────────────────────┘
```

**關鍵設計**：所有東西放同一個 FastAPI app、同一個 port、同一個容器。
- 前端 → React build 完放進 `app/static/`，FastAPI 用 StaticFiles 服務
- A2A Agents → 用 `app.mount(path, asgi_app)` 掛載
- Orchestrator → 透過 httpx 打 `localhost:8080/a2a/...`（loopback 但走真實 HTTP）

## 6.2 FastAPI 主程式

```python
# app/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.agents.market_analyst import build_market_analyst_a2a_app
from app.agents.trading_strategist import build_trading_strategist_a2a_app
from app.routers import analyze, data

def create_app() -> FastAPI:
    app = FastAPI(title="StockPulse AI")

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:8080"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 路由
    app.include_router(data.router)      # /api/data/*
    app.include_router(analyze.router)   # /api/analyze/*

    @app.get("/health")
    def health():
        return {"status": "ok"}

    # 把 A2A app 當 sub-application mount
    app.mount("/a2a/market-analyst", build_market_analyst_a2a_app())
    app.mount("/a2a/trading-strategist", build_trading_strategist_a2a_app())

    # 靜態前端
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists() and any(static_dir.iterdir()):
        app.mount("/", StaticFiles(directory=static_dir, html=True))

    return app

app = create_app()
```

## 6.3 寫 API Route

### 資料代理（給前端畫 K 線用）

```python
# app/routers/data.py

import yfinance as yf
from fastapi import APIRouter

router = APIRouter(prefix="/api/data", tags=["data"])

@router.get("/quote/{ticker}")
def get_quote(ticker: str) -> dict:
    info = yf.Ticker(ticker).info
    return {
        "ticker": ticker,
        "price": info.get("currentPrice", 0),
        "change_pct": ...,
    }

@router.get("/history/{ticker}")
def get_history(ticker: str, period: str = "3mo") -> dict:
    hist = yf.Ticker(ticker).history(period=period)
    return {
        "dates": hist.index.strftime("%Y-%m-%d").tolist(),
        "close": hist["Close"].tolist(),
        # ...
    }
```

### 分析入口

```python
# app/routers/analyze.py

from fastapi import APIRouter, HTTPException
from app.orchestrator import analyze_ticker

router = APIRouter(prefix="/api/analyze", tags=["analyze"])

@router.get("/{ticker}")
async def analyze(ticker: str) -> dict:
    try:
        return await analyze_ticker(ticker.upper())
    except Exception as e:
        raise HTTPException(500, f"分析失敗：{e}") from e
```

## 6.4 React 前端（Vite + TypeScript）

### 初始化專案

```bash
cd frontend
npm install  # package.json 已寫好依賴
```

### 主頁面

```tsx
// frontend/src/pages/Dashboard.tsx

import { useState } from "react";
import { AnalysisCard } from "../components/AnalysisCard";
import { StrategyCard } from "../components/StrategyCard";

export function Dashboard() {
  const [ticker, setTicker] = useState("TSM");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  async function analyze() {
    setLoading(true);
    const r = await fetch(`/api/analyze/${ticker}`);
    setData(await r.json());
    setLoading(false);
  }

  return (
    <div className="app">
      <h1>StockPulse AI</h1>
      <input value={ticker} onChange={(e) => setTicker(e.target.value)} />
      <button onClick={analyze} disabled={loading}>
        {loading ? "分析中..." : "AI 分析"}
      </button>

      {data && (
        <div className="grid">
          <AnalysisCard data={data.market_analysis} />
          <StrategyCard data={data.trading_strategy} />
        </div>
      )}
    </div>
  );
}
```

### Vite 設定（自動 proxy 到後端）

```ts
// frontend/vite.config.ts

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: path.resolve(__dirname, "../app/static"),  // build 到後端的 static 目錄
    emptyOutDir: true,
  },
  server: {
    proxy: {
      "/api": "http://localhost:8080",
      "/a2a": "http://localhost:8080",
    },
  },
});
```

## 6.5 開發流程

### 模式 A：前後端分離跑（推薦開發時用）

```bash
# Terminal 1：後端
uv run uvicorn app.main:app --reload --port 8080

# Terminal 2：前端 dev server（hot reload）
cd frontend && npm run dev
# 開 http://localhost:5173
```

前端 Vite dev server 會自動 proxy `/api` 跟 `/a2a` 到 `localhost:8080`。

### 模式 B：整合在一起（部署前驗證）

```bash
# 1. Build 前端到 app/static
cd frontend && npm run build && cd ..

# 2. 啟動後端
uv run uvicorn app.main:app --port 8080

# 3. 開 http://localhost:8080（前端由 FastAPI 服務）
```

## 6.6 整合測試

```bash
# 健康檢查
curl localhost:8080/health
# {"status":"ok","service":"stockpulse-ai"}

# 資料代理
curl localhost:8080/api/data/quote/TSM | jq

# A2A AgentCard
curl localhost:8080/a2a/market-analyst/.well-known/agent-card.json | jq

# 完整分析（會打 LLM，約 30-60 秒）
curl localhost:8080/api/analyze/TSM | jq
```

## 6.7 Phase 6 驗證

完成這個 Phase 你應該能：

- [ ] 用 `app.mount()` 把 A2A app 掛到 FastAPI 上
- [ ] 設定 Vite proxy 到後端，前後端分離開發
- [ ] 開 `localhost:8080`（或 `5173`）看到完整 Dashboard
- [ ] 輸入股票代碼 → 等 30-60 秒看到兩個 AI 分析結果

## 為什麼這一步重要？

不論是 ADK 還是 LangGraph，最終都要包成「使用者能用的服務」。FastAPI + React 是 Python AI 應用的主流組合，學會這個架構模板，你的下一個 AI 專案 80% 程式碼都能複用。

---

**下一步**：[`07-CloudRun-部署.md`](./07-CloudRun-部署.md) — 上線給全世界看
