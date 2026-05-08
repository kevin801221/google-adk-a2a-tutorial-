# Phase 7：Docker + Cloud Run 部署

> ⏱ 約 30 分鐘  
> 🎯 把整個專案打包成容器，部署到 Google Cloud Run，拿到一個全世界能用的 URL

## 7.1 為什麼選 Cloud Run？

| 選項 | 痛點 |
|---|---|
| 自己買 VPS（DigitalOcean、Linode） | 要管 Linux、SSH、nginx、SSL |
| AWS Lambda | 冷啟動、容器大小限制 |
| Heroku | 已停止免費方案 |
| **Google Cloud Run** | ✅ 完全 serverless、按用量計費、零流量時免費、自動 HTTPS |

Cloud Run = 給你一個 **Docker image**，它幫你跑、自動擴縮、給 URL。沒流量時 instance 數量 = 0，不扣錢。

## 7.2 寫 Dockerfile

```dockerfile
# syntax=docker/dockerfile:1.7

# Stage 1: 建前端（Node）
FROM node:20-alpine AS frontend-builder
WORKDIR /fe
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build
# Vite outDir 設定會把產物放到 ../app/static

# Stage 2: Python runtime
FROM python:3.13-slim AS runtime

# 從官方 image 複製 uv（極快的 Python 套件管理器）
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /srv

# 先複製依賴定義（layer cache 友善）
COPY pyproject.toml uv.lock* ./
RUN uv sync --no-dev --frozen 2>/dev/null || uv sync --no-dev

# 複製後端
COPY app/ ./app/
COPY spec/ ./spec/

# 複製前端 build 產物
COPY --from=frontend-builder /app/static ./app/static

# Cloud Run 預設 PORT=8080
ENV PORT=8080
EXPOSE 8080

CMD ["sh", "-c", "uv run uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
```

**Multi-stage build 的好處**：最終 image 只含 Python runtime，**不含 node_modules**。Image 從 1.5GB 壓到 600MB。

## 7.3 一次性 GCP 設定

```bash
PROJECT_ID=your-gcp-project-id   # 改成你的 project ID
REGION=asia-east1

# 1. 切到對的帳號 + project
gcloud config set account YOUR_PERSONAL_GMAIL
gcloud config set project $PROJECT_ID

# 2. 啟用必要 API
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com \
  generativelanguage.googleapis.com

# 3. 建立 Artifact Registry（存 Docker image）
gcloud artifacts repositories create stockpulse \
  --repository-format=docker \
  --location=$REGION
```

## 7.4 用 Secret Manager 管 API Key

**不要**把 API key 寫進指令或 image：

```bash
# 從 https://aistudio.google.com/apikey 拿到的 key
echo -n "AIza..." | gcloud secrets create stockpulse-api-key \
  --data-file=- \
  --replication-policy=automatic

# 給 Cloud Run runtime SA 讀 secret 權限
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')
gcloud secrets add-iam-policy-binding stockpulse-api-key \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

## 7.5 Build & Push Image

**不需要本機 Docker daemon**！用 Cloud Build 在雲端建：

```bash
IMAGE=$REGION-docker.pkg.dev/$PROJECT_ID/stockpulse/app:latest

gcloud builds submit --tag $IMAGE
```

Cloud Build 會：
1. 把當前目錄打包傳上雲端
2. 雲端跑 `docker build`（含 multi-stage）
3. push 到你的 Artifact Registry

第一次 build 約 1-2 分鐘。

## 7.6 部署到 Cloud Run

```bash
gcloud run deploy stockpulse-ai \
  --image $IMAGE \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --concurrency 10 \
  --min-instances 0 \
  --max-instances 10 \
  --timeout 300 \
  --set-secrets GOOGLE_API_KEY=stockpulse-api-key:latest \
  --set-env-vars "GEMINI_MODEL=gemini-2.5-flash"
```

各參數說明：
- `--memory 1Gi`：1GB 記憶體（LLM client 載入需要）
- `--cpu 1`：1 vCPU
- `--concurrency 10`：每個 instance 最多同時處理 10 個請求
- `--min-instances 0`：沒流量縮到 0（最省錢，但會冷啟動）
- `--timeout 300`：300 秒請求超時（LLM 慢時不會被切斷）
- `--set-secrets`：把 Secret Manager 的值掛成環境變數（**不會出現在指令歷史**）

部署成功會看到：
```
Service URL: https://stockpulse-ai-71015428361.asia-east1.run.app
```

## 7.7 寫回 A2A_BASE_URL

A2A Agent Card 需要知道自己的 public URL：

```bash
SERVICE_URL=$(gcloud run services describe stockpulse-ai \
  --region $REGION --format='value(status.url)')

gcloud run services update stockpulse-ai \
  --region $REGION \
  --update-env-vars "A2A_BASE_URL=$SERVICE_URL,ALLOWED_ORIGINS=$SERVICE_URL"
```

## 7.8 驗證部署

```bash
# 1. 健康檢查
curl $SERVICE_URL/health
# {"status":"ok","service":"stockpulse-ai"}

# 2. 兩張 AgentCard
curl $SERVICE_URL/a2a/market-analyst/.well-known/agent-card.json
curl $SERVICE_URL/a2a/trading-strategist/.well-known/agent-card.json

# 3. 完整分析（首次冷啟動約 60s）
curl $SERVICE_URL/api/analyze/TSM
```

開瀏覽器到 `$SERVICE_URL` 看 Dashboard！

## 7.9 後續更新流程

改完程式碼後，重新 build + deploy 只要兩行：

```bash
gcloud builds submit --tag $IMAGE
gcloud run deploy stockpulse-ai --image $IMAGE --region $REGION
```

## 7.10 看 Logs

```bash
# 最近 50 行
gcloud run services logs read stockpulse-ai --region $REGION --limit 50

# 即時 tail
gcloud run services logs tail stockpulse-ai --region $REGION
```

或到 [Cloud Console](https://console.cloud.google.com/run) → 你的 service → Logs 頁籤。

## 7.11 成本估算

Cloud Run 計費邏輯：
- **Active CPU time**：實際處理請求時的 CPU 秒數
- **Memory time**：實際 instance 存活時的記憶體秒數
- **Request count**：請求數量

對學習專案：
- 沒流量 → instance = 0 → **完全免費**
- 一天 100 次請求（每次 30s）→ 約 **$0.10/天**
- 100 萬次免費額度

> 想保持低延遲？設 `--min-instances 1`，但會持續扣費（約 $5-10/月）。

## 7.12 出問題怎麼辦？

| 症狀 | 可能原因 | 解法 |
|---|---|---|
| 部署失敗 `403 Permission denied` | 用錯 GCP 帳號（公司帳號被擋） | `gcloud config set account YOUR_PERSONAL@gmail.com` |
| 啟動 crash `Invalid API key` | Secret 沒掛上 | 確認 Step 7.4 的 IAM binding 跑過 |
| `429 Too Many Requests` from Yahoo | egress IP 被限流 | tools.py 已有 5 分鐘 cache；嚴重時加 Cloud NAT |
| 冷啟動超過 30 秒 | 載入 LLM client + ADK | 設 `--min-instances 1`（會扣費）或加暖機 cron |
| 前端載入但 API 回 CORS 錯誤 | `ALLOWED_ORIGINS` 沒包含 service URL | 重跑 Step 7.7 |

## 7.13 想刪除（停止扣費）

```bash
gcloud run services delete stockpulse-ai --region $REGION
gcloud artifacts repositories delete stockpulse --location $REGION
gcloud secrets delete stockpulse-api-key
```

## 7.14 Phase 7 驗證

完成這個 Phase 你應該能：

- [ ] 寫 multi-stage Dockerfile（Node build → Python runtime）
- [ ] 用 Cloud Build 在雲端 build image
- [ ] 用 Secret Manager 安全管理 API key
- [ ] 用 `gcloud run deploy` 部署 + 取得 public URL
- [ ] 開瀏覽器看到自己的 Dashboard 在 https://*.run.app 上跑

## 為什麼這一步重要？

「能跑在你電腦上」跟「能跑在 cloud 給別人用」之間有一道牆。Cloud Run 是 2026 年最好爬過這道牆的工具——同樣是容器，**比 Kubernetes 簡單 10 倍，比 Lambda 自由 10 倍**。

下次你做任何 Python AI 專案，這套 Dockerfile + gcloud 流程都能直接複用。

---

## 🎉 完成！

你已經做完 7 個 Phase，從 AI Studio 驗證 prompt，一路到 Cloud Run 上線。

接下來可以挑戰：
- ⭐ 加入第三個 Agent（CrewAI 或 AutoGen），透過 A2A 串接
- ⭐ 加用戶認證（Firebase Auth）
- ⭐ 加 GitHub Actions CI/CD 自動部署
- ⭐ 把 Trading Strategist 拆成獨立 Cloud Run service（Phase B）

回到 [`00-總覽.md`](./00-總覽.md) 看完整地圖。
