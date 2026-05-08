# StockPulse AI — 股市智慧儀表板 產品需求文件 (PRD)

**版本:** 1.2.0  
**作者:** Kevin Luo  
**日期:** 2026-05-01  
**狀態:** Capstone 實戰專案 — Phase A 落地中  
**更新紀錄:**
- v1.1：新增 Podcast 觀點融合功能（模組九）
- v1.2：新增 Phase A 落地範圍註記，鎖定單容器部署架構

---

## 🎯 Phase A 落地範圍（2026-05-01）

本 PRD 描述「完整產品願景」。實際落地走分階段策略，**Phase A 為最小可行版本**。

### Phase A 包含
- ✅ Market Analyst Agent（ADK）：股票基本面分析、健康度評分
- ✅ Trading Strategist Agent（LangGraph）：技術指標、交易訊號、風險評估
- ✅ A2A Protocol 互通（同容器內 HTTP loopback，介面與多服務版一致）
- ✅ FastAPI 後端 + React Dashboard 前端
- ✅ Yahoo Finance 即時資料 + in-memory cache
- ✅ Docker 容器化 + Cloud Run 部署（單一 service）

### Phase A 暫不實作（保留擴充點）
- ⏸ 模組九 Podcast 觀點融合
- ⏸ 用戶認證（Firebase Auth）+ 訂閱（Stripe）
- ⏸ News Sentiment Agent（CrewAI）
- ⏸ WebSocket 即時推送
- ⏸ Vertex AI Agent Engine 部署
- ⏸ 多 Cloud Run service 拆分（程式碼預留環境變數切換）

> 完整架構決策見 [spec.md](./spec.md)。

---

## 一、產品願景與故事

### 1.1 背景故事：為什麼需要 StockPulse AI？

在 2024-2025 年，AI Agent 生態系統迎來爆發式成長。Google 推出了 ADK（Agent Development Kit）、A2A Protocol（Agent-to-Agent 通訊協定），LangChain 團隊推出 LangGraph。然而，大多數教學僅停留在「Hello World」層級的 Agent Demo，缺乏一個**完整串接多技術棧的實戰案例**。

**StockPulse AI 誕生的初衷：** 透過一個真實的股市分析場景，將 Google AI 生態系統中的核心技術——ADK、LangGraph、A2A Protocol、FastAPI、Cloud Run——全部串接起來，讓學員從零到一體驗「多 Agent 協作」的完整開發流程。

### 1.2 產品定位

StockPulse AI 是一個 **教學型 Capstone 專案**，同時也是一個**可投入生產的股市分析平台原型**。它展示了：

- 如何讓**兩個不同框架的 AI Agent 互相協作**
- 如何將 Agent 系統包裝成**可部署的 API 服務**
- 如何用**現代前端技術**呈現 AI 分析結果

### 1.3 目標受眾

| 受眾 | 痛點 | StockPulse 如何解決 |
|------|------|---------------------|
| AI 開發者 | 不知道如何將多個 Agent 框架整合 | 提供 ADK + LangGraph + A2A 的完整整合範例 |
| 量化交易愛好者 | 缺乏 AI 驅動的分析工具 | 提供即時技術指標計算與 AI 生成的交易建議 |
| 雲端架構師 | 不確定 Agent 系統如何部署 | 提供 Docker + Cloud Run 的完整部署方案 |
| 全端工程師 | 想了解 AI Agent 如何與前端整合 | 展示 FastAPI → React Dashboard 的資料流 |

---

## 二、系統架構

### 2.1 高層架構圖

```
┌─────────────────────────────────────────────────────────────────┐
│                     📱 Frontend (React Dashboard)                │
│              即時股市圖表 · AI 分析報告 · 交易訊號卡片             │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP / REST API
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    🌐 API Gateway (FastAPI)                      │
│  /api/data/quote · /api/indicators · /api/analyze               │
│  /api/podcast/process · /api/podcast/confirm   ← v1.1 新增      │
└────────────────────────────┬────────────────────────────────────┘
                             │
       ┌─────────────────────┼─────────────────────┐
       │                     │                     │
       ▼                     │                     ▼
┌──────────────┐             │          ┌─────────────────────┐
│ 🎙️ Podcast   │             │          │ 📊 Yahoo Finance    │
│ Processor    │             │          │ 數據源               │
│ (v1.1 新增)  │             │          └─────────────────────┘
│              │             │                     │
│ yt-dlp 下載   │             │                     │
│ Gemini 轉錄   │             │                     │
│ 人工審核      │             │                     │
└──────┬───────┘             │                     │
       │ podcast_context     │                     │
       └─────────────────────┤                     │
                             ▼                     │
                    A2A Coordinator                 │
            ┌────────────────┴────────────────┐    │
            │                                  │    │
            ▼ A2A Protocol                    ▼    │
   ┌─────────────────────┐          ┌─────────────────────┐
   │  📊 Market Analyst   │◄──A2A──►│ 📈 Trading Strategist│
   │  (ADK Agent)         │          │  (LangGraph Agent)  │
   │                      │          │                     │
   │ • 即時報價獲取        │          │ • 技術指標計算       │
   │ • 新聞情緒分析        │          │ • 交易訊號生成       │
   │ • 健康度評分          │          │ • 風險評估分析       │
   │                      │          │ • Podcast 觀點融合 ← │
   └─────────────────────┘          └─────────────────────┘
```

### 2.2 技術棧總覽

| 層級 | 技術 | 用途 |
|------|------|------|
| **AI 框架** | Google ADK | 建構 Market Analyst Agent（資料蒐集、新聞分析） |
| **AI 框架** | LangGraph (LangChain) | 建構 Trading Strategist Agent（策略分析、風險評估） |
| **AI 模型** | Gemini 2.0 Flash | 驅動兩個 Agent 的 LLM 推理引擎 |
| **通訊協定** | A2A Protocol | Agent 間的標準化任務傳遞與結果交換 |
| **後端 API** | FastAPI | RESTful API Gateway，統一對外服務端點 |
| **數據源** | Yahoo Finance (yfinance) | 即時股票報價、歷史價格、公司資訊、新聞 |
| **技術分析** | Pandas + 自建模組 | MA、RSI、MACD、Bollinger Bands 計算 |
| **前端** | React (規劃) / HTML Dashboard (Demo) | 互動式股市儀表板 UI |
| **容器化** | Docker + docker-compose | 微服務容器化與本地編排 |
| **部署** | Google Cloud Run | 無伺服器雲端部署 |
| **視覺化** | Matplotlib | 技術指標圖表（價格走勢、RSI、MACD） |

---

## 三、核心功能模組

### 3.1 模組一：Yahoo Finance 資料層

**功能描述：** 從 Yahoo Finance 即時獲取全球股票數據，支援美股（NVDA）和台股（2330.TW）。

**三大核心函式：**

| 函式 | 輸入 | 輸出 | 說明 |
|------|------|------|------|
| `get_stock_info(ticker)` | 股票代碼 | 基本面資訊字典 | 現價、本益比、市值、52 週高低、成交量 |
| `get_stock_history(ticker, period)` | 股票代碼 + 週期 | 歷史數據摘要 | 起始/結束價、變動百分比、均量 |
| `get_market_news(ticker)` | 股票代碼 | 新聞列表 | 最新 5 則相關新聞標題與連結 |

**支援的時間週期：** `1mo`、`3mo`、`6mo`、`1y`

---

### 3.2 模組二：技術指標計算引擎

**功能描述：** 計算專業級技術分析指標，生成買賣訊號。

| 指標 | 計算方式 | 訊號判讀 |
|------|----------|----------|
| **MA20 / MA50** | 20 日 / 50 日簡單移動平均 | MA20 > MA50 = 多頭排列 (📈) |
| **RSI (14 日)** | 相對強弱指數 | > 70 超買 / < 30 超賣 / 30-70 中性 |
| **MACD** | EMA12 - EMA26，信號線 EMA9 | MACD > Signal = 看漲交叉 |
| **Bollinger Bands** | 20 日均線 ± 2 倍標準差 | 觸及上軌 = 潛在回調 / 觸及下軌 = 潛在反彈 |

**額外輸出：**
- 綜合評分（0-100 分）
- 趨勢判斷（多頭/空頭/盤整）
- 交叉訊號偵測

**視覺化：** 三合一技術分析圖表（價格+MA+布林帶 / RSI / MACD）

---

### 3.3 模組三：ADK Market Analyst Agent

**框架：** Google Agent Development Kit (ADK)

**ADK 核心元件應用：**

| 元件 | 用途 |
|------|------|
| `LlmAgent` | 基於 Gemini 的智慧分析代理 |
| `FunctionTool` | 將 `get_stock_info`、`get_market_news` 等函式註冊為工具 |
| `ParallelAgent` | 並行執行資料蒐集（報價 + 新聞同時抓取） |
| `SequentialAgent` | 順序執行分析流水線（蒐集 → 分析 → 評分） |
| `Runner` | 執行代理並管理 Session 狀態 |

**Agent 職責：**
1. 蒐集股票基本面資訊（價格、市值、本益比）
2. 抓取並分析市場新聞情緒
3. 整合資訊生成市場分析報告
4. 計算股票健康度評分

---

### 3.4 模組四：LangGraph Trading Strategist Agent

**框架：** LangGraph (LangChain 生態)

**StateGraph 設計：**

```
[START] → compute_indicators → strategy_analysis → risk_assessment → [END]
```

| 節點 | 功能 | LLM 介入 |
|------|------|----------|
| `compute_indicators` | 計算技術指標，注入狀態 | ❌ 純計算 |
| `strategy_analysis` | 生成交易策略（BUY/SELL/HOLD） | ✅ Gemini 推理 |
| `risk_assessment` | 風險評估與部位建議 | ✅ Gemini 推理 |

**策略輸出包含：**
- 交易訊號（BUY / SELL / HOLD）
- 建議進場價位
- 止損價位（-5% ~ -8%）
- 止盈價位（+10% ~ +15%）
- 信心度分數（0-100%）
- 風險等級（LOW / MEDIUM / HIGH）
- 部位大小建議（佔總資產比例）

---

### 3.5 模組五：A2A Protocol 串接

**功能描述：** 透過 A2A（Agent-to-Agent）Protocol 連接 ADK Agent 與 LangGraph Agent。

**Agent Card 定義：**

每個 Agent 透過 **Agent Card** 宣告自身能力：

```json
{
  "name": "StockPulse Market Analyst",
  "type": "ADK Agent",
  "capabilities": [
    {"id": "stock_analysis", "input": {"ticker": "string"}},
    {"id": "market_overview"}
  ]
}
```

```json
{
  "name": "StockPulse Trading Strategist",
  "type": "LangGraph Agent",
  "capabilities": [
    {"id": "technical_analysis", "input": {"ticker": "string", "period": "string"}},
    {"id": "trading_signal", "input": {"ticker": "string"}}
  ]
}
```

**A2A Coordinator 流程：**
1. 接收使用者查詢（股票代碼）
2. 透過 A2A 發送任務給 Market Analyst Agent
3. 透過 A2A 發送任務給 Trading Strategist Agent
4. 整合兩個 Agent 的回應
5. 回傳統一的分析報告

---

### 3.6 模組六：FastAPI 後端 API

**API 端點設計：**

| 方法 | 路徑 | 功能 | 回應格式 |
|------|------|------|----------|
| GET | `/` | 服務狀態 | `{service, status, version}` |
| GET | `/api/health` | 健康檢查 | `{status: "healthy"}` |
| GET | `/api/data/quote/{ticker}` | 即時報價 | 股票基本面 JSON |
| GET | `/api/data/history/{ticker}` | 歷史數據 | 歷史價格摘要 JSON |
| GET | `/api/data/indicators/{ticker}` | 技術指標 | 所有指標值 JSON |
| GET | `/api/analyze/{ticker}` | 完整 AI 分析 | A2A 協調結果 JSON |

**API 特性：**
- Swagger UI 自動文件 (`/docs`)
- ReDoc 替代文件 (`/redoc`)
- CORS 跨域支援
- 錯誤處理與 HTTP 狀態碼

---

### 3.7 模組七：前端 Dashboard

**Demo 版（Notebook 內嵌 HTML）：**
- 深色主題（深藍漸層背景 `#0f172a → #1e293b`）
- Grid 佈局的指標卡片（股票代碼、現價、RSI、MA 趨勢、MACD、布林帶）
- 視覺化顏色編碼（綠色=看漲、紅色=看跌、黃色=中性）
- 響應式設計（`grid-template-columns: repeat(auto-fit, minmax(200px, 1fr))`）

---

### 3.8 模組八：Docker + Cloud Run 部署

**微服務架構（docker-compose）：**

| 服務 | 端口 | 說明 |
|------|------|------|
| `market-analyst` | 8001 | ADK Agent 服務 |
| `trading-strategist` | 8002 | LangGraph Agent 服務 |
| `api-gateway` | 8000 | FastAPI 統一入口 |

**Cloud Run 部署參數：**
- 記憶體：2Gi
- 超時：300 秒
- 區域：`asia-east1`（台灣最近）
- 認證：允許未認證存取（Demo 用途）

---

### 3.9 模組九：Podcast 觀點融合（v1.1 新增）

**功能描述：** 讓使用者將信任的財經 Podcast 觀點注入 AI 分析流程，實現「人類專家智慧 + AI 分析」的融合。

**Phase 1 目標 Podcast：**

| Podcast | 主題特色 | 市場 |
|---------|----------|------|
| 股癌 (Gooaye) | 個股深度分析、市場觀點 | 台股為主 |
| 兆華與股惑仔 | 投資策略、產業分析 | 台股為主 |
| 財經皓角 | 財經新聞解析、概念股 | 台股為主 |

**核心流程（Human-in-the-loop）：**

```
使用者貼上 Podcast YouTube URL
        │
        ▼
  ┌─────────────────────────┐
  │  1. yt-dlp 下載音訊      │
  │  2. Gemini 2.0 Flash    │
  │     轉錄 + 結構化摘要    │
  └───────────┬─────────────┘
              ▼
  ┌─────────────────────────┐
  │  3. 使用者審核 / 編輯    │ ← Human-in-the-loop
  │     確認摘要正確性        │
  └───────────┬─────────────┘
              ▼ 確認後
  注入 A2A Coordinator
  Trading Strategist 批判性融合
```

**三個核心函式：**

| 函式 | 功能 | 輸入 | 輸出 |
|------|------|------|------|
| `download_audio(url)` | 從 YouTube/RSS 下載音訊 | URL | 本地音訊檔路徑 |
| `transcribe_and_summarize(audio_path, target_tickers)` | Gemini 轉錄 + 結構化摘要 | 音訊檔 + 可選關注股票 | 結構化 JSON |
| `review_and_confirm(summary)` | 人工審核後儲存 | 摘要 dict | 確認後的 dict |

**儲存設計（方案 B — 每集獨立 JSON）：**

```
podcast_insights/
├── 2026-04-05_股癌_EP120.json
├── 2026-04-01_財經皓角_EP88.json
└── ...
```

**Insight 結構化分類：**

| type | 說明 | 範例 |
|------|------|------|
| `stock` | 個股分析（含 sentiment） | 台積電 CoWoS 產能看法 |
| `strategy` | 通用交易心法 | 分批建倉、停損紀律 |
| `sector` | 產業觀點（含 sentiment） | 半導體族群展望 |
| `macro` | 總體經濟觀點 | 升息循環影響 |

**Agent 融合方式：**
- Trading Strategist 的 system prompt 被指示「批判性地評估 Podcast 觀點」
- 明確標註哪些判斷受 Podcast 影響
- 說明是否同意該觀點及理由

**新增 FastAPI 端點：**

| 方法 | 路徑 | 功能 |
|------|------|------|
| POST | `/api/podcast/process` | 上傳 URL + ticker，回傳摘要供審核 |
| POST | `/api/podcast/confirm` | 確認摘要，可觸發帶 Podcast context 的完整分析 |
| GET | `/api/podcast/list` | 列出所有已處理的 Podcast 集數 |
| GET | `/api/podcast/search?ticker=2330.TW` | 依股票代號搜尋相關觀點 |

> 完整設計文件：`docs/plans/2026-04-05-podcast-insights-design.md`

---

## 四、數據流與使用者旅程

### 4.1 核心使用者流程

```
使用者輸入股票代碼 (e.g., "NVDA")
        │
        ▼
  ┌─ FastAPI 接收請求 ─┐
  │                     │
  ▼                     ▼
Market Analyst      Trading Strategist
(ADK Agent)         (LangGraph Agent)
  │                     │
  │ 蒐集基本面           │ 計算技術指標
  │ 分析新聞情緒         │ 生成交易訊號
  │ 評估健康度           │ 評估風險等級
  │                     │
  └────────┬────────────┘
           │ A2A 整合
           ▼
    統一分析報告
    ┌─────────────┐
    │ 市場分析      │
    │ 技術指標      │
    │ 交易訊號      │
    │ 風險評估      │
    │ 建議行動      │
    └─────────────┘
           │
           ▼
    Dashboard 呈現
    （圖表 + 卡片 + 報告）
```

### 4.2 單次分析的技術調用鏈

1. **使用者** → `GET /api/analyze/NVDA`
2. **FastAPI** → 呼叫 `stockpulse_coordinator("NVDA")`
3. **Coordinator** → A2A Task → **Market Analyst Agent**
   - → `get_stock_info("NVDA")` → Yahoo Finance API
   - → `get_stock_history("NVDA", "6mo")` → Yahoo Finance API
   - → `get_market_news("NVDA")` → Yahoo Finance API
   - → Gemini LLM 生成分析報告
4. **Coordinator** → A2A Task → **Trading Strategist Agent**
   - → `compute_indicators_node` → 計算 MA/RSI/MACD/BB
   - → `strategy_analysis_node` → Gemini LLM 生成交易策略
   - → `risk_assessment_node` → Gemini LLM 評估風險
5. **Coordinator** → 整合兩個 Agent 結果
6. **FastAPI** → 回傳 JSON → **Dashboard** 渲染

---

## 五、專案的教學故事線

### 第一幕：基礎建設（Cell 1-6）
> 「每個 AI 應用都始於數據。我們先建立堅實的資料層。」

- 安裝環境、設定 API Key
- 建立三個資料獲取函式（報價/歷史/新聞）
- 實際測試：抓取 NVIDIA 即時數據

**學習重點：** Yahoo Finance API 使用、Python 資料處理

### 第二幕：技術分析引擎（Cell 7-9）
> 「有了數據，我們需要將它轉化為洞察。技術指標是量化交易的語言。」

- 實作四大技術指標（MA、RSI、MACD、Bollinger Bands）
- 綜合訊號判讀邏輯
- Matplotlib 三合一技術分析圖表

**學習重點：** 金融技術分析基礎、Pandas 數據處理、Matplotlib 視覺化

### 第三幕：ADK Agent 登場（Cell 10-13）
> 「現在，讓 AI 來讀懂這些數字。Google ADK 讓我們用幾行程式碼就能建立智慧代理。」

- 介紹 ADK 五大核心元件
- 建立 Market Analyst Agent
- Agent 自動蒐集資料、生成分析報告

**學習重點：** Google ADK 架構、LlmAgent、FunctionTool、Runner 概念

### 第四幕：LangGraph Agent 加入（Cell 14-18）
> 「一個 Agent 不夠，我們需要專家分工。LangGraph 讓我們建立有狀態的分析流水線。」

- 介紹 LangGraph StateGraph 概念
- 設計三節點分析流程圖
- 整合 Gemini LLM 進行策略推理

**學習重點：** LangGraph 架構、StateGraph、Nodes/Edges、MessagesState

### 第五幕：A2A — 讓 Agent 對話（Cell 19-23）
> 「兩個 Agent 各有所長，但只有讓它們互相溝通，才能發揮 1+1>2 的效果。」

- 定義 Agent Card（身份與能力宣告）
- 建立 A2A Coordinator
- 執行端對端協調流程
- 整合並展示完整分析報告

**學習重點：** A2A Protocol 設計、Agent Card 規範、多 Agent 協調模式

### 第六幕：FastAPI — 從 Notebook 到 API（Cell 24-27）
> 「好的 AI 不該被困在 Notebook 裡。FastAPI 讓我們把 Agent 系統變成可供任何人使用的服務。」

- 建立 RESTful API（6 個端點）
- 整合 Swagger 自動文件
- 端到端 API 測試

**學習重點：** FastAPI 路由、中介軟體、錯誤處理、API 設計最佳實踐

### 第七幕：Dashboard — 讓數據說話（Cell 28-29）
> 「最終使用者不看 JSON，他們看的是精美的儀表板。」

- 建立深色主題互動式 Dashboard
- Grid 佈局的指標卡片
- 顏色編碼的即時數據呈現

**學習重點：** 前端設計、CSS Grid、資料視覺化、UX 設計

### 第八幕：部署上雲（Cell 30-31）
> 「從本地到雲端，只差一個 `gcloud run deploy`。」

- Docker 容器化（Dockerfile + docker-compose）
- Cloud Run 四步部署
- 生產環境架構設計

**學習重點：** Docker、Cloud Run、微服務架構、GCP 部署

---

## 六、可拓展方向

### 6.1 Agent 層拓展

| 方向 | 說明 | 難度 | 價值 |
|------|------|------|------|
| **新增 Sentiment Agent** | 獨立的新聞/社群情緒分析 Agent，整合 Twitter/Reddit 數據 | ⭐⭐⭐ | 提升分析維度 |
| **新增 Portfolio Agent** | 投資組合管理 Agent，進行資產配置與再平衡 | ⭐⭐⭐⭐ | 實現完整投資流程 |
| **Agent 記憶系統** | 為 Agent 加入長期記憶，追蹤歷史分析準確度 | ⭐⭐⭐ | 讓 Agent 越用越準 |
| **多 Agent 辯論機制** | 讓看多/看空 Agent 互相辯論，產生更平衡的建議 | ⭐⭐⭐⭐ | 減少單一偏見 |
| **人機協作介面** | Agent 提出建議後等待人類確認再執行 | ⭐⭐ | Human-in-the-loop |

### 6.2 數據層拓展

| 方向 | 說明 | 難度 | 價值 |
|------|------|------|------|
| **替代數據源** | 整合 Alpha Vantage、Polygon.io、Bloomberg API | ⭐⭐ | 數據多元化 |
| **台股深度支援** | 整合證交所 API、FinLab 台股數據 | ⭐⭐⭐ | 本地化價值 |
| **即時串流數據** | 使用 WebSocket 接收即時行情推送 | ⭐⭐⭐ | 即時性提升 |
| **另類數據** | 衛星圖像、供應鏈數據、專利分析 | ⭐⭐⭐⭐⭐ | 差異化競爭力 |
| **宏觀經濟指標** | 整合 Fed 利率、CPI、PMI 等經濟數據 | ⭐⭐ | 更全面的分析 |

### 6.3 分析引擎拓展

| 方向 | 說明 | 難度 | 價值 |
|------|------|------|------|
| **ML 價格預測** | 使用 LSTM/Transformer 進行價格預測 | ⭐⭐⭐⭐ | 預測能力 |
| **回測引擎** | 整合 Backtrader/Zipline 進行策略回測 | ⭐⭐⭐ | 策略驗證 |
| **因子分析** | 多因子模型（價值、動量、品質） | ⭐⭐⭐⭐ | 量化選股 |
| **選擇權定價** | Black-Scholes、Greeks 計算 | ⭐⭐⭐ | 衍生品支援 |
| **風險矩陣** | VaR、CVaR、最大回撤計算 | ⭐⭐⭐ | 專業風控 |

### 6.4 前端與體驗拓展

| 方向 | 說明 | 難度 | 價值 |
|------|------|------|------|
| **React SPA** | 完整的 React + TypeScript 前端應用 | ⭐⭐⭐ | 專業級 UI |
| **即時圖表** | D3.js / ECharts 互動式 K 線圖 | ⭐⭐⭐ | 專業交易體驗 |
| **AI 對話介面** | 自然語言查詢股票分析（ChatBot） | ⭐⭐⭐ | 降低使用門檻 |
| **推播通知** | 交易訊號觸發時自動推播（Line/Telegram） | ⭐⭐ | 即時行動 |
| **移動端 App** | React Native / Flutter 行動應用 | ⭐⭐⭐⭐ | 隨時隨地分析 |

### 6.5 基礎設施拓展

| 方向 | 說明 | 難度 | 價值 |
|------|------|------|------|
| **GKE 部署** | Kubernetes 容器編排 | ⭐⭐⭐⭐ | 企業級擴展 |
| **CI/CD Pipeline** | GitHub Actions + Cloud Build 自動部署 | ⭐⭐⭐ | DevOps 最佳實踐 |
| **監控告警** | Datadog / Cloud Monitoring + 告警規則 | ⭐⭐⭐ | 運維保障 |
| **快取層** | Redis 快取常用查詢結果 | ⭐⭐ | 效能優化 |
| **向量資料庫** | Milvus/Pinecone 存儲 Agent 記憶 | ⭐⭐⭐ | 知識累積 |
| **成本優化** | Committed Use Discounts、自動縮放 | ⭐⭐ | 降低成本 |

### 6.6 商業化拓展

| 方向 | 說明 | 難度 | 價值 |
|------|------|------|------|
| **SaaS 訂閱制** | 免費/Pro/Enterprise 三級訂閱 | ⭐⭐⭐⭐ | 營收模式 |
| **券商 API 對接** | 整合 Interactive Brokers / Alpaca / Shioaji | ⭐⭐⭐⭐ | 一鍵下單 |
| **白標方案** | 為金融機構提供客製化的分析平台 | ⭐⭐⭐⭐⭐ | B2B 市場 |
| **教育平台** | 將 Capstone 包裝為付費課程 | ⭐⭐ | 知識變現 |

---

## 七、技術亮點與創新

### 7.1 多框架 Agent 協作

**創新點：** 業界首個在單一專案中同時展示 ADK + LangGraph + A2A Protocol 整合的教學案例。

- ADK 負責「感知」（數據蒐集與理解）
- LangGraph 負責「思考」（策略推理與決策）
- A2A Protocol 負責「溝通」（Agent 間的標準化資訊交換）

### 7.2 三層 LangGraph 節點設計

```
compute_indicators（純計算）→ strategy_analysis（LLM 推理）→ risk_assessment（LLM 驗證）
```

這種設計將「確定性計算」與「LLM 推理」分離，既保證了技術指標的精確性，又利用了 LLM 的語意理解能力。

### 7.3 Agent Card 標準化

每個 Agent 都有結構化的能力宣告（Agent Card），包含：
- 身份資訊（名稱、版本、類型）
- 端點定義（REST API 路徑）
- 能力清單（輸入/輸出規格）

這為未來的 Agent 生態系統互通奠定基礎。

---

## 八、非功能性需求

### 8.1 效能

| 指標 | 目標 | 說明 |
|------|------|------|
| 報價 API 回應時間 | < 2 秒 | Yahoo Finance API 延遲 |
| 完整分析回應時間 | < 30 秒 | 包含兩次 LLM 推理 |
| 並發支援 | 50 QPS | Cloud Run 自動擴展 |

### 8.2 可靠性

- Yahoo Finance API 降級處理（返回 mock 數據）
- LLM API 重試機制（3 次重試）
- 健康檢查端點供負載均衡器使用

### 8.3 安全性

- API Key 透過環境變數注入，不硬編碼
- CORS 白名單（生產環境需縮限）
- Cloud Run IAM 認證（生產環境啟用）

---

## 九、簡報內容建議大綱

> 以下大綱供 PPT Agent 產生簡報使用

### 簡報結構（建議 25-30 頁）

1. **封面頁** — StockPulse AI：Google AI 生態系統全棧實戰
2. **問題陳述** — 為什麼需要多 Agent 協作的股市分析平台？
3. **產品定位** — 教學型 Capstone + 生產級原型
4. **目標受眾** — AI 開發者 / 量化愛好者 / 雲端架構師 / 全端工程師
5. **技術棧總覽** — ADK × LangGraph × A2A × FastAPI × Cloud Run × Gemini Multimodal
6. **系統架構圖** — 全景架構展示（含 Podcast Processor）
7. **資料層設計** — Yahoo Finance 即時數據獲取
8. **技術指標引擎** — MA / RSI / MACD / Bollinger Bands
9. **技術分析圖表** — 三合一視覺化展示
10. **ADK Agent 設計** — Market Analyst 的五大元件
11. **LangGraph Agent 設計** — Trading Strategist 的三節點流程
12. **A2A Protocol** — Agent 間如何對話？
13. **Agent Card 規範** — 標準化的能力宣告
14. **A2A Coordinator** — 端對端協調流程
15. **Podcast 融合：為什麼？** — AI 不該只看數字，人類專家的洞察也是關鍵資訊源
16. **Podcast 融合：怎麼做？** — yt-dlp → Gemini 多模態轉錄 → 結構化摘要 → 人工審核
17. **Podcast 融合：儲存設計** — 每集獨立 JSON、四種 Insight 類型、ticker 標籤篩選
18. **Podcast 融合：Agent 批判性融合** — 不盲從、標註影響、說明同意/反對理由
19. **Podcast 融合：台股 Podcast 生態** — 股癌 / 兆華與股惑仔 / 財經皓角 實戰案例
20. **FastAPI 後端** — RESTful API 十大端點（含 Podcast 四個新端點）
21. **Dashboard 展示** — 深色主題互動式儀表板
22. **Docker 容器化** — 微服務架構設計
23. **Cloud Run 部署** — 四步上雲
24. **數據流全景** — 從使用者輸入到結果呈現（含 Podcast 支線）
25. **技術亮點** — 多框架協作 / 三層節點 / Agent Card 標準化 / Gemini 多模態應用
26. **可拓展方向（一）** — Agent 層與數據層
27. **可拓展方向（二）** — 分析引擎與前端體驗
28. **可拓展方向（三）** — 基礎設施與商業化（含 Podcast Phase 2：美股、向量搜尋、RSS 追蹤）
29. **學習路徑** — 推薦的延伸學習資源
30. **Q&A** — 問題與討論

---

## 十、參考資源

| 資源 | 連結 |
|------|------|
| Google Gemini API | https://ai.google.dev/ |
| Google AI Studio | https://aistudio.google.com/ |
| ADK GitHub | https://github.com/google/adk |
| A2A SDK | https://github.com/google/a2a-sdk |
| LangGraph 文件 | https://langchain-ai.github.io/langgraph/ |
| LangChain 文件 | https://python.langchain.com/ |
| FastAPI 文件 | https://fastapi.tiangolo.com/ |
| yfinance GitHub | https://github.com/ranaroussi/yfinance |
| Cloud Run 文件 | https://cloud.google.com/run/docs |

---

*本文件由 Kevin 撰寫，用於 StockPulse AI Capstone 專案的產品規劃與簡報製作。*
