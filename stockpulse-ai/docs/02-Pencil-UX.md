# Phase 2：Pencil.dev UI/UX 設計

> ⏱ 約 30 分鐘  
> 🎯 在 IDE 裡用 AI 直接畫 UI，不再 Figma → 前端「翻譯損失」

## Pencil.dev 是什麼？

傳統流程：
```
設計師 → Figma → PDF/截圖 → 工程師對著看 → 寫 React  → 跟設計差 30%
```

Pencil.dev 的革命性做法：
```
設計檔（.pen）放在 git repo → AI 助手讀 .pen 直接生成 React 程式碼
```

差異：
- **Figma**：閉源檔案、複製成本高、設計與程式碼分離
- **Pencil**：純文字 `.pen` 檔（其實是加密 JSON），存在 Git 裡，AI 可讀可寫

## 2.1 安裝 Pencil.dev

### 在 Cursor / VS Code 裝擴充套件

1. 開啟 Extensions（`Cmd+Shift+X` / `Ctrl+Shift+X`）
2. 搜尋 **Pencil.dev**
3. 安裝並啟用

### 在 Claude Code 中啟用 MCP

如果你用 Claude Code，Pencil 透過 MCP 整合，可以直接：
- 讀 `.pen` 檔的設計規格
- 取設計 tokens（顏色、字型、間距）
- 生成像素級精確的 React 程式碼

## 2.2 初始化 Pencil 專案

在專案根目錄執行：

```bash
npx pencil init
```

會建立：
```
.pencil/
  ├── config.json
  └── tokens.json    # 設計 tokens
designs/
  └── landing.pen    # 設計檔案
```

## 2.3 設計 Landing Page

打開 `designs/landing.pen`，在 Pencil 畫布中設計四個區塊：

### Section 1 — Hero
```
┌────────────────────────────────────────────┐
│   StockPulse AI                            │
│   AI-Powered Stock Market Intelligence     │
│                                            │
│   [開始免費試用]  [查看 Demo]              │
│                                            │
│   背景：深色漸層 + 股市走勢動畫            │
└────────────────────────────────────────────┘
```

### Section 2 — Features
三欄卡片：
- ⚡ 即時行情
- 🤖 AI 分析
- 📈 策略建議

### Section 3 — Dashboard Preview
儀表板截圖預覽 + 互動動畫

### Section 4 — Pricing
Free / Pro / Enterprise 三個方案

## 2.4 設計 Dashboard 內頁

打開（或新建）`designs/dashboard.pen`：

```
┌────────────────────────────────────────────┐
│  Sidebar  │     主內容區                   │
│  ┌───────┐│ 股票搜尋 [TSM]    [+自選股]    │
│  │全市場 ││────────────────────────────── │
│  │自選股 ││ 即時股價卡片                   │
│  │策略   ││ ┌────┐ ┌────┐ ┌────┐ ┌────┐  │
│  │設定   ││ │TSM │ │NVDA│ │AAPL│ │GOOGL│  │
│  └───────┘│ │+2.3│ │-1.1│ │+0.5│ │+1.8 │  │
│           │ └────┘ └────┘ └────┘ └────┘  │
│           │────────────────────────────── │
│           │ K線圖           AI 分析卡片    │
│           │ /\    /\        健康度: 8.2/10│
│           │/  \  /  \       風險: LOW     │
│           │    \/           信號: BUY     │
└───────────┴────────────────────────────────┘
```

## 2.5 從 Pencil 導出為 React 程式碼

在 Cursor / Claude Code 的 Agent 模式中下指令：

```
請讀取 designs/dashboard.pen 的設計，
轉換為 React + TailwindCSS 程式碼，
保留所有設計細節（顏色、間距、字型）。
```

Pencil 的 MCP Server 會：
1. 讀取 `.pen` 檔的設計規格
2. 取得 design tokens
3. 生成像素級精確的 React 程式碼

## 2.6 簡化版本（本專案採用）

> ⚠️ 為了讓教學專案聚焦在 Agent + A2A 部分，本專案的前端**沒有用 Pencil 完整流程**，而是手寫一個極簡 React + Vite Dashboard。
>
> Pencil.dev 的價值在於「AI-native 設計→程式碼」的工作流，建議當你做正式產品時再採用。

本專案的前端結構：

```
frontend/
├── src/
│   ├── pages/
│   │   └── Dashboard.tsx        ← 主頁面
│   ├── components/
│   │   ├── AnalysisCard.tsx     ← Market Analysis 卡片
│   │   └── StrategyCard.tsx     ← Trading Strategy 卡片
│   ├── main.tsx                 ← 入口
│   └── styles.css               ← 純 CSS（沒用 Tailwind）
├── index.html
├── vite.config.ts
└── package.json
```

詳見 [`06-FastAPI-React.md`](./06-FastAPI-React.md)。

## 2.7 Phase 2 驗證

完成這個 Phase 你應該能：

- [ ] 在 IDE 裡安裝並啟用 Pencil.dev（或了解它的價值，後續產品再採用）
- [ ] 知道「設計檔放在 git」這個概念跟傳統 Figma 流程的差異
- [ ] 對 Dashboard 的版面配置有清楚的想像

## 為什麼這一步重要？

設計階段花 30 分鐘想清楚版面，比寫到一半才發現「這個元件擺哪裡」省 3 小時。即使不用 Pencil，**先用紙筆或任何工具畫過版面**再開始寫前端。

---

**下一步**：[`03-ADK-Agent.md`](./03-ADK-Agent.md) — 寫第一個 Agent
