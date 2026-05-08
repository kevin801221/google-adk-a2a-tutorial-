# StockPulse AI

> 股市智慧儀表板 SaaS — Google AI 生態系全攻略 Capstone 期末專案
>
> **Phase A 落地版**：單一 Cloud Run service，所有教學概念皆完整露出。

## 教學概念全覽

| 概念 | 在本專案中的呈現 |
|---|---|
| AI Studio Prompt 驗證 | `spec/prompts/*.md`（系統指令） |
| ADK Agent | `app/agents/market_analyst/`（基本面分析） |
| LangGraph Agent | `app/agents/trading_strategist/`（技術指標 + 風險評估） |
| A2A Protocol | FastAPI mount 兩個 A2A Starlette app；orchestrator 走真實 HTTP |
| FastAPI 後端 | `app/main.py`、`app/routers/` |
| React 前端 | `frontend/`（Vite + TypeScript） |
| Docker 容器化 | `Dockerfile` multi-stage（Node build → Python runtime） |
| Cloud Run 部署 | 見 [`DEPLOY.md`](./DEPLOY.md) |

## 架構

```
┌──────────── Cloud Run (單一 service, port 8080) ────────────┐
│                                                              │
│  FastAPI                                                     │
│  ├─ /                       靜態前端（React build）           │
│  ├─ /api/data/*             yfinance + cache                 │
│  ├─ /api/analyze/{ticker}   Orchestrator 入口                │
│  ├─ /a2a/market-analyst/*   ADK Agent (Starlette mounted)    │
│  └─ /a2a/trading-strategist/* LangGraph Agent (mounted)      │
│                                                              │
│  Orchestrator → httpx → localhost:8080/a2a/...               │
│  （真正的 A2A HTTP，未來拆服務只改 base URL）                  │
└──────────────────────────────────────────────────────────────┘
```

詳細決策見 [`spec/spec.md`](./spec/spec.md)。

## 快速開始（本地）

```bash
# 1. 後端
uv sync
cp .env.example .env  # 填入 GOOGLE_API_KEY

# 2. 前端
cd frontend && npm install && npm run build && cd ..

# 3. 啟動
uv run uvicorn app.main:app --reload --port 8080

# 4. 開啟
open http://localhost:8080
```

## 部署到 Cloud Run

詳見 [`DEPLOY.md`](./DEPLOY.md)。一句話版本：

```bash
gcloud builds submit --tag asia-east1-docker.pkg.dev/$PROJECT_ID/stockpulse/app
gcloud run deploy stockpulse-ai \
  --image asia-east1-docker.pkg.dev/$PROJECT_ID/stockpulse/app \
  --region asia-east1 --allow-unauthenticated \
  --set-secrets GOOGLE_API_KEY=stockpulse-api-key:latest
```

## 專案結構

```
.
├── spec/                    架構決策、PRD、prompts
├── app/                     FastAPI + Agents
│   ├── main.py              入口（mount A2A apps）
│   ├── orchestrator.py      A2A client，協調兩個 agent
│   ├── agents/
│   │   ├── market_analyst/    ← ADK
│   │   └── trading_strategist/ ← LangGraph
│   └── routers/             FastAPI 路由
├── frontend/                React + Vite SPA
├── tests/                   pytest
├── Dockerfile               multi-stage build
├── pyproject.toml           uv 管理
└── DEPLOY.md                Cloud Run 部署 step-by-step
```

## 開發

```bash
# 後端 hot reload
uv run uvicorn app.main:app --reload --port 8080

# 前端 dev server（會 proxy /api 與 /a2a 到後端）
cd frontend && npm run dev  # http://localhost:5173

# 測試
uv run pytest
```

## License

MIT
