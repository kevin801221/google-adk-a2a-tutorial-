# Google ADK × A2A 全攻略教學 Repo

> Google AI 生態系（ADK / A2A / Gemini / Cloud Run）完整教學素材：
> 從觀念筆記本一路到可部署的 SaaS Capstone 專案。

## 內容結構

```
.
├── notebooks/adk-learning/          ← ADK 觀念與工具學習筆記本
│   ├── ADK_Learning_tools.ipynb
│   └── ADK_Learning_tool_multi_agents.ipynb
│
└── stockpulse-ai/                    ← Capstone 專案：StockPulse AI 股市儀表板
    ├── README.md                     專案說明
    ├── DEPLOY.md                     Cloud Run 部署指南
    ├── spec/                         架構決策、PRD、prompts
    ├── app/                          FastAPI + ADK Agent + LangGraph Agent
    ├── frontend/                     React + Vite SPA
    ├── docs/                         七篇主題教學文件
    └── StockPulse_AI_完整實戰.ipynb  完整實戰 notebook
```

## 教學路徑建議

1. **先讀觀念筆記本** — `notebooks/adk-learning/`
   - `ADK_Learning_tools.ipynb`：ADK 與 Tool 使用基礎
   - `ADK_Learning_tool_multi_agents.ipynb`：多 Agent 協作
2. **再進 Capstone 實戰** — `stockpulse-ai/`
   - 從 `docs/00-總覽.md` 起手，依 01 → 07 的順序學
   - 跟著 `StockPulse_AI_完整實戰.ipynb` 一步步建構整個系統
3. **本地跑起來** — 見 `stockpulse-ai/README.md`「快速開始」
4. **部署上 Cloud Run** — 見 `stockpulse-ai/DEPLOY.md`

## 涵蓋主題

| 主題 | 對應檔案 |
|---|---|
| AI Studio Prompt 驗證 | `stockpulse-ai/spec/prompts/` |
| ADK Agent | `stockpulse-ai/app/agents/market_analyst/` |
| LangGraph Agent | `stockpulse-ai/app/agents/trading_strategist/` |
| A2A Protocol | `stockpulse-ai/app/main.py`（FastAPI mount A2A apps） |
| FastAPI 後端 | `stockpulse-ai/app/` |
| React 前端 | `stockpulse-ai/frontend/` |
| Docker 容器化 | `stockpulse-ai/Dockerfile` |
| Cloud Run 部署 | `stockpulse-ai/DEPLOY.md` |

## 環境需求

- Python 3.11+（後端用 [`uv`](https://docs.astral.sh/uv/) 管理 packages）
- Node.js 20+（前端 Vite）
- Google AI Studio API key（`GOOGLE_API_KEY`）
- 部署到 Cloud Run 需 GCP 帳號與 `gcloud` CLI

## License

MIT
