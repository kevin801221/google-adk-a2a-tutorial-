# StockPulse AI — 架構決策文件 (spec.md)

**版本**：Phase A v1.0  
**最後更新**：2026-05-01  
**作者**：Kevin Luo

> 本文件記錄落地實作的「架構決策」與「權衡理由」。  
> 完整功能需求請見 [PRD.md](./PRD.md)。  
> 完整教學文件請見 `../StockPulse_AI_Capstone_專案文件.docx`。

---

## 1. 落地策略：Phase A 單容器部署

### 1.1 為什麼選 Phase A

原 Capstone 文件規劃 4 個獨立 Cloud Run service（frontend / backend / market-analyst / trading-strategist），但實際落地有三個痛點：

| 痛點 | 影響 |
|---|---|
| 冷啟動雪崩 | 一個請求要連續喚醒 3 個容器，首次延遲 8–15 秒 |
| 成本過高 | 4 個 service × min-instance=1 才能避免冷啟動 |
| A2A 跨服務複雜度 | 需要 Service Account、IAM、retry，超出教學範圍 |

**決策**：落地走「單一 Cloud Run service」，但**保留所有教學概念**的程式碼結構。

### 1.2 取捨

| 保留 | 犧牲 |
|---|---|
| ADK + LangGraph 雙框架 | 多服務獨立部署 |
| 真實 A2A HTTP 通訊（loopback） | 多 region / 多 service 容錯 |
| FastAPI + React 前後端 | 完整微服務架構 |
| Docker 容器化 | 各 agent 獨立擴縮容 |
| Cloud Run 部署 | — |

### 1.3 如何升級到多服務（Phase B 路徑）

Phase A 的程式碼設計**故意不耦合**：
- Orchestrator 透過 `A2A_BASE_URL` 環境變數呼叫 agent endpoint
- 預設 `http://localhost:8080`（loopback 到自己）
- 未來若要拆 service，**只需改環境變數為遠端 URL**，程式碼零修改

---

## 2. 系統架構

### 2.1 部署視圖（Phase A 落地版）

```
┌────────────── Google Cloud Run (asia-east1) ──────────────┐
│                                                            │
│  Service: stockpulse-ai                                    │
│  Image:   asia-east1-docker.pkg.dev/{PROJECT}/stockpulse   │
│  Port:    8080                                             │
│  Memory:  1Gi                                              │
│  CPU:     1                                                │
│  Concurrency: 10                                           │
│  Min instances: 0  (Phase A 接受冷啟動)                    │
│  Max instances: 10                                         │
│                                                            │
│  Secret Manager:                                           │
│   └─ GOOGLE_API_KEY                                        │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### 2.2 應用視圖（容器內）

```
┌─────────────── FastAPI app (uvicorn, :8080) ──────────────┐
│                                                            │
│  路由樹：                                                   │
│  ├─ /                       靜態前端（React build 產物）    │
│  ├─ /api/data/*             yfinance + cache               │
│  ├─ /api/analyze/{ticker}   ★ Orchestrator 入口            │
│  ├─ /a2a/market-analyst/*   ADK Agent (mounted Starlette)  │
│  └─ /a2a/trading-strategist/* LangGraph Agent (mounted)    │
│                                                            │
│  /api/analyze 流程：                                        │
│   1. httpx → http://localhost:8080/a2a/market-analyst      │
│   2. httpx → http://localhost:8080/a2a/trading-strategist  │
│   3. 整合 → 回傳 JSON                                       │
│                                                            │
│  ★ A2A 是真正的 HTTP 呼叫，只是 host=localhost              │
└────────────────────────────────────────────────────────────┘
```

### 2.3 為什麼 Mount 而非多 process

| 方案 | 評估 |
|---|---|
| Multi-process（每 agent 一個 uvicorn） | ❌ Cloud Run 只開單 port，需要 supervisor |
| ASGI mount（選用） | ✅ 一個 uvicorn 處理多個 ASGI app |
| In-process function call | ❌ 失去 A2A HTTP 教學價值 |

FastAPI 支援 `app.mount(path, asgi_app)`，可把 `to_a2a()` 回傳的 Starlette app 掛在子路徑。Orchestrator 透過 `httpx` 呼叫 `localhost:8080/a2a/...`，**走真正的 ASGI 請求路徑**，不是函式呼叫。

---

## 3. 技術選型決策

### 3.1 套件版本鎖定

| 套件 | 版本 | 備註 |
|---|---|---|
| Python | 3.13 | 與全域 .venv 一致 |
| google-adk | ≥1.28.1 | 已安裝；含 `to_a2a()` helper |
| a2a-sdk | latest | ADK 的 A2A 整合依賴 |
| langgraph | latest | 獨立 agent 框架展示 |
| langchain-google-genai | latest | LangGraph 連 Gemini |
| fastapi | latest | API 框架 |
| uvicorn[standard] | latest | ASGI server |
| yfinance | latest | 股市資料 |
| httpx | latest | A2A client |
| python-dotenv | latest | 本地開發 |

### 3.2 模型選擇

文件原寫 `gemini-3-flash`，**但截至 2026-05 該名稱未公開**。實作時鎖定：

- **首選**：`gemini-2.5-flash`（穩定、便宜、夠用）
- **Fallback**：透過環境變數 `GEMINI_MODEL` 動態切換，方便將來改用更新版本

### 3.3 認證模式

| 環境 | 認證 | 設定 |
|---|---|---|
| 本地開發 | `.env` + `GOOGLE_API_KEY` | `dotenv` 載入 |
| Cloud Run | Secret Manager | `--set-secrets GOOGLE_API_KEY=stockpulse-api-key:latest` |

不在 `--set-env-vars` 寫死 API key（避免 log 洩漏）。

### 3.4 A2A 實作風格（教學重點）

刻意展示「同一協定，不同框架」：

| Agent | 框架 | 包裝 A2A 方式 |
|---|---|---|
| Market Analyst | Google ADK | `to_a2a(agent)` 高階 helper |
| Trading Strategist | LangGraph | 直接用 `a2a-sdk` 的 `AgentExecutor` 自訂 |

學員可看到：A2A 不綁定特定框架，任何 agent 都能對外提供 A2A 介面。

---

## 4. 專案結構

```
google-ADK-A2A-stock-project/
├── spec/
│   ├── spec.md                    ← 本文件
│   ├── PRD.md                     ← 產品需求（從根目錄搬入）
│   └── prompts/
│       ├── market_analyst.md      ← System instruction（從 AI Studio 驗證後固化）
│       └── trading_strategist.md
├── app/                           ← 後端 + Agent 主程式
│   ├── main.py                    ← FastAPI entry，mount A2A apps
│   ├── config.py                  ← 環境變數
│   ├── orchestrator.py            ← /api/analyze 的 A2A client 呼叫
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── market_analyst/
│   │   │   ├── __init__.py
│   │   │   ├── agent.py           ← ADK LlmAgent 定義
│   │   │   ├── tools.py           ← yfinance 工具函式
│   │   │   └── a2a_app.py         ← to_a2a() 包裝
│   │   └── trading_strategist/
│   │       ├── __init__.py
│   │       ├── graph.py           ← LangGraph StateGraph
│   │       ├── indicators.py      ← MA/RSI/MACD 計算
│   │       └── a2a_app.py         ← 自訂 a2a-sdk AgentExecutor
│   ├── routers/
│   │   ├── data.py                ← /api/data/* (yfinance proxy + cache)
│   │   └── analyze.py             ← /api/analyze/{ticker}
│   └── static/                    ← Vite build 產物（COPY 進 image）
├── frontend/                      ← React + Vite 前端原始碼
│   ├── src/
│   │   ├── App.tsx
│   │   ├── pages/Dashboard.tsx
│   │   └── components/
│   ├── package.json
│   ├── vite.config.ts
│   └── index.html
├── tests/
│   ├── test_indicators.py         ← 純函式測試
│   └── test_orchestrator.py       ← Mock A2A 測試
├── Dockerfile                     ← multi-stage：node build → python runtime
├── .dockerignore
├── pyproject.toml                 ← uv 管理
├── uv.lock
├── .env.example
├── .gitignore
├── cloudbuild.yaml                ← (選配) Cloud Build CI
├── README.md
└── DEPLOY.md                      ← Cloud Run 部署 step-by-step
```

---

## 5. 部署流程（Cloud Run）

### 5.1 前置作業

```bash
# 1. 設定 GCP project（個人帳號）
gcloud config set account kilong31442@gmail.com
gcloud config set project <YOUR_PROJECT_ID>

# 2. 啟用必要 API
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com \
  aiplatform.googleapis.com

# 3. 建立 Artifact Registry
gcloud artifacts repositories create stockpulse \
  --repository-format=docker \
  --location=asia-east1

# 4. 把 GOOGLE_API_KEY 存到 Secret Manager
echo -n "$GOOGLE_API_KEY" | gcloud secrets create stockpulse-api-key \
  --data-file=- --replication-policy=automatic
```

### 5.2 一鍵部署

```bash
# Build + push image（Cloud Build 在雲端建，本地不需 Docker）
gcloud builds submit --tag \
  asia-east1-docker.pkg.dev/$PROJECT_ID/stockpulse/app

# Deploy
gcloud run deploy stockpulse-ai \
  --image asia-east1-docker.pkg.dev/$PROJECT_ID/stockpulse/app \
  --region asia-east1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --concurrency 10 \
  --min-instances 0 \
  --max-instances 10 \
  --timeout 300 \
  --set-secrets GOOGLE_API_KEY=stockpulse-api-key:latest \
  --set-env-vars "GEMINI_MODEL=gemini-2.5-flash,A2A_BASE_URL=http://localhost:8080"
```

### 5.3 驗證

```bash
SERVICE_URL=$(gcloud run services describe stockpulse-ai \
  --region asia-east1 --format='value(status.url)')

# Health check
curl $SERVICE_URL/health

# 完整分析（會冷啟動，首次約 10s）
curl $SERVICE_URL/api/analyze/TSM

# A2A AgentCard（外部可見，證明 A2A endpoint 真的存在）
curl $SERVICE_URL/a2a/market-analyst/.well-known/agent.json
curl $SERVICE_URL/a2a/trading-strategist/.well-known/agent.json
```

---

## 6. 風險與緩解

| 風險 | 緩解 |
|---|---|
| Yahoo Finance 在 Cloud Run egress IP 被 429 | in-memory TTL cache（5 min）+ retry with backoff；備援切 Alpha Vantage |
| LLM 請求慢導致 Cloud Run timeout | timeout 設 300s；前端顯示 loading 狀態 |
| 冷啟動延遲 | 健康檢查端點 `/health` 不依賴 LLM；未來可加 Cloud Scheduler 暖機 |
| API Key 洩漏 | Secret Manager + 不寫進 git + `.env.example` 只放 placeholder |
| CORS 攻擊 | 鎖定前端網域，不開 `*` |
| 並發過高吃光記憶體 | `--concurrency 10` 限制同時請求數 |

---

## 7. 不在範圍內（Phase A 不做）

- ❌ 用戶認證（Firebase Auth）
- ❌ 訂閱付費（Stripe）
- ❌ Podcast 觀點融合（PRD v1.1 模組九）
- ❌ News Sentiment Agent（CrewAI）
- ❌ WebSocket 即時推送
- ❌ 多 region 部署
- ❌ Vertex AI Agent Engine
- ❌ CI/CD 自動部署（手動 `gcloud builds submit` 即可）

這些功能設計上**保留擴充點**（PRD 中標註），Phase B/C 可加。

---

## 8. Definition of Done（Phase A）

- [ ] `uv sync` 可以安裝所有依賴
- [ ] `uv run uvicorn app.main:app` 本地可啟動
- [ ] `curl localhost:8080/api/analyze/TSM` 回傳完整 JSON（含市場分析+交易策略）
- [ ] `curl localhost:8080/a2a/market-analyst/.well-known/agent.json` 回傳 AgentCard
- [ ] `curl localhost:8080/a2a/trading-strategist/.well-known/agent.json` 回傳 AgentCard
- [ ] 前端 `/` 可開啟 Dashboard，輸入 ticker 看到分析結果
- [ ] `docker build` + `docker run` 本地能跑通
- [ ] `gcloud run deploy` 後 public URL 可訪問
- [ ] README + DEPLOY 文件齊全
