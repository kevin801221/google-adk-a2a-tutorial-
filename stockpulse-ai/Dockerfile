# syntax=docker/dockerfile:1.7

# ============ Stage 1: 建前端 ============
FROM node:20-alpine AS frontend-builder
WORKDIR /fe
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build
# 產物會在 ../app/static (vite.config.ts outDir 設定)

# ============ Stage 2: Python runtime ============
FROM python:3.13-slim AS runtime

# 安裝 uv（極快的 Python 套件管理器）
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /srv

# 先複製依賴定義，利用 layer cache
COPY pyproject.toml uv.lock* ./

# 安裝依賴（只裝 production，不裝 dev）
RUN uv sync --no-dev --frozen 2>/dev/null || uv sync --no-dev

# 複製後端程式碼
COPY app/ ./app/
COPY spec/ ./spec/

# 複製前端 build 產物（從 stage 1）
COPY --from=frontend-builder /app/static ./app/static

# Cloud Run 預設 PORT=8080
ENV PORT=8080
EXPOSE 8080

# uv run 啟動 uvicorn
CMD ["sh", "-c", "uv run uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
