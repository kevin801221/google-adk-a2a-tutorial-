# StockPulse AI — Cloud Run 部署指南

> Phase A：單一 Cloud Run service，所有元件在同一容器。

## 一、前置作業（只做一次）

### 1.1 切到個人 GCP 帳號 + 專案

```bash
# 切換 gcloud 帳號
gcloud config set account kilong31442@gmail.com
gcloud config set project your-gcp-project-id

# 確認
gcloud config list
```

### 1.2 啟用必要 API

```bash
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com \
  aiplatform.googleapis.com \
  generativelanguage.googleapis.com
```

### 1.3 建立 Artifact Registry（存 Docker image）

```bash
gcloud artifacts repositories create stockpulse \
  --repository-format=docker \
  --location=asia-east1 \
  --description="StockPulse AI images"
```

### 1.4 把 GOOGLE_API_KEY 存進 Secret Manager

```bash
# 從 https://aistudio.google.com/apikey 取得 API key
echo -n "AIza..." | gcloud secrets create stockpulse-api-key \
  --data-file=- \
  --replication-policy=automatic

# 確認
gcloud secrets versions access latest --secret=stockpulse-api-key
```

### 1.5 給 Cloud Run runtime SA 讀 Secret 的權限

```bash
PROJECT_ID=your-gcp-project-id
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')

gcloud secrets add-iam-policy-binding stockpulse-api-key \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

## 二、本地驗證（部署前）

```bash
# 安裝 Python 依賴
uv sync

# 安裝前端依賴 + build
cd frontend && npm install && npm run build && cd ..

# 跑起來
GOOGLE_API_KEY=AIza... uv run uvicorn app.main:app --host 0.0.0.0 --port 8080

# 開另一個 terminal 測試
curl localhost:8080/health
curl localhost:8080/a2a/market-analyst/.well-known/agent.json
curl localhost:8080/api/analyze/TSM
```

開瀏覽器 <http://localhost:8080> 看 Dashboard。

## 三、Docker 本地驗證

```bash
docker build -t stockpulse-ai:local .
docker run --rm -p 8080:8080 \
  -e GOOGLE_API_KEY=AIza... \
  stockpulse-ai:local

# 測試
curl localhost:8080/health
```

## 四、部署到 Cloud Run

### 4.1 Build + Push image（用 Cloud Build，不需本地 Docker）

```bash
PROJECT_ID=your-gcp-project-id
REGION=asia-east1
IMAGE=$REGION-docker.pkg.dev/$PROJECT_ID/stockpulse/app:latest

gcloud builds submit --tag $IMAGE
```

### 4.2 Deploy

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

### 4.3 設定 A2A_BASE_URL（重要！）

部署成功後 Cloud Run 會給一個 URL，把它寫回環境變數讓 A2A AgentCard 能正確 self-reference：

```bash
SERVICE_URL=$(gcloud run services describe stockpulse-ai \
  --region $REGION --format='value(status.url)')

gcloud run services update stockpulse-ai \
  --region $REGION \
  --update-env-vars "A2A_BASE_URL=$SERVICE_URL,ALLOWED_ORIGINS=$SERVICE_URL"
```

### 4.4 驗證

```bash
echo "Service URL: $SERVICE_URL"

curl $SERVICE_URL/health
curl $SERVICE_URL/a2a/market-analyst/.well-known/agent.json
curl $SERVICE_URL/a2a/trading-strategist/.well-known/agent.json
curl $SERVICE_URL/api/analyze/TSM
```

開瀏覽器 `$SERVICE_URL` 看 Dashboard。

## 五、後續更新流程（簡化版）

```bash
# 改完 code 後
gcloud builds submit --tag $IMAGE
gcloud run deploy stockpulse-ai --image $IMAGE --region $REGION
```

## 六、檢查 logs

```bash
gcloud run services logs read stockpulse-ai --region $REGION --limit 50

# 即時 tail
gcloud run services logs tail stockpulse-ai --region $REGION
```

## 七、刪除（避免持續扣費）

Cloud Run 預設 min-instances=0，沒流量不會扣錢。但若要徹底刪：

```bash
gcloud run services delete stockpulse-ai --region $REGION
gcloud artifacts repositories delete stockpulse --location $REGION
gcloud secrets delete stockpulse-api-key
```

## 八、常見問題

| 症狀 | 原因 | 解法 |
|---|---|---|
| `403 Permission denied to enable service` | 帳號權限不足 | 確認用個人帳號（kilong31442），不是工作帳號 |
| `429 Too Many Requests` from Yahoo | egress IP 被限流 | tools.py 已有 5 分鐘 cache；嚴重時加 Cloud NAT |
| 冷啟動超過 10s | first request 載入 LLM client | 加 `--min-instances 1`（會持續扣費） |
| `Invalid API key` | Secret 沒掛上 | 檢查 `--set-secrets` 與 IAM binding |
| A2A AgentCard URL 是 localhost | 沒設 `A2A_BASE_URL` | 跑 4.3 步驟 |
