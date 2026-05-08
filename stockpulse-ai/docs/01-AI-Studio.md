# Phase 1：AI Studio 構思與 Prompt 驗證

> ⏱ 約 20 分鐘  
> 🎯 用免費的 Google AI Studio 確認你的 Prompt 設計能否產生想要的回應，**還沒寫一行程式**。

## 為什麼從這裡開始？

在投入時間寫 ADK Agent 之前，**先驗證 LLM 真的能做你想要的事**。Prompt 寫不好，再厲害的 Agent 框架也救不回來。

AI Studio 是 Google 提供的 Web UI，可以：
- 直接跟 Gemini 聊天 → 驗證 prompt 文案
- 設定 Structured Output（JSON Schema） → 驗證資料格式穩定性
- **完全免費**，不需要 API key（之後寫程式才需要）

## 1.1 開啟 AI Studio

到 <https://aistudio.google.com>，用 Google 帳號登入。左側點選 **Build**，選 **Create new prompt**。

## 1.2 設計 Market Analyst 的 Prompt

我們要做的第一個 Agent 是「股市分析師」，職責是：
- 看股票資料 → 寫出分析報告
- 給「健康度評分」（1-10）
- 標註「風險等級」（LOW / MEDIUM / HIGH）

把以下 **System Instruction** 貼進 AI Studio 左側設定區：

```
你是 StockPulse AI 的市場分析師，專業領域為股票基本面分析。

當收到股票代碼時，請輸出 JSON 格式的分析報告，包含：
- ticker（股票代碼）
- company_name（公司名）
- market_summary（市場概況，100 字內）
- fundamentals（PE、殖利率、市值等）
- health_score（健康度 1-10）
- risk_level（LOW / MEDIUM / HIGH）
- risk_factors（風險因子清單）
- recommendation（建議，繁體中文 2-3 句）

語言一律使用繁體中文，語氣專業但易懂。
```

## 1.3 開啟 Structured Output（重要）

點選右側 **Tools** → **Structured output** → 開啟。

點擊 **Edit JSON** 貼入：

```json
{
  "type": "object",
  "properties": {
    "ticker": { "type": "string" },
    "company_name": { "type": "string" },
    "market_summary": { "type": "string" },
    "health_score": { "type": "number", "minimum": 1, "maximum": 10 },
    "fundamentals": {
      "type": "object",
      "properties": {
        "pe_ratio": { "type": "number" },
        "dividend_yield": { "type": "number" }
      }
    },
    "risk_level": { "type": "string", "enum": ["LOW", "MEDIUM", "HIGH"] },
    "risk_factors": { "type": "array", "items": { "type": "string" } },
    "recommendation": { "type": "string" }
  },
  "required": ["ticker", "health_score", "risk_level"]
}
```

> **為什麼要 Structured Output？**  
> LLM 預設會用自然語言回應，但程式串接時你需要的是「穩定的 JSON 格式」。
> Structured Output 強制 LLM 按 schema 輸出，這樣你的 Python 程式就能直接 `json.loads()` 解析，不用寫繁瑣的字串處理。

## 1.4 測試：模擬輸入股票資料

在輸入框貼入：

```
請分析這家公司：

ticker: TSM
company_name: Taiwan Semiconductor Manufacturing
current_price: 396.06
previous_close: 393.83
market_cap: 2030000000000
pe_ratio: 28.5
dividend_yield: 0.013
52_week_high: 410
52_week_low: 167
```

按 **Run**。你應該看到類似這樣的回應：

```json
{
  "ticker": "TSM",
  "company_name": "Taiwan Semiconductor Manufacturing",
  "market_summary": "TSM 近期股價穩定上漲，當前 396.06 美元接近 52 週高點...",
  "health_score": 8,
  "risk_level": "MEDIUM",
  "fundamentals": {
    "pe_ratio": 28.5,
    "dividend_yield": 0.013
  },
  "risk_factors": [
    "本益比偏高，估值壓力存在",
    "股價接近 52 週高點，短期回調風險"
  ],
  "recommendation": "TSM 為晶圓代工龍頭，基本面穩健..."
}
```

## 1.5 測試 Trading Strategist 的 Prompt

新建一個 prompt，貼入：

```
你是量化交易策略師。當收到技術指標數據時，輸出 JSON：

{
  "technical_summary": "技術面摘要",
  "signal": "BUY | SELL | HOLD",
  "entry_price": 進場價,
  "stop_loss": 止損價（建議 -5% 至 -8%）,
  "take_profit": 止盈價（建議 +10% 至 +15%）,
  "confidence_score": 信心度 0-100,
  "reasoning": "邏輯說明（繁體中文）"
}

判斷規則：
- BUY：MA 黃金交叉 + RSI < 70 + MACD 多頭
- SELL：MA 死亡交叉 + RSI > 70 + MACD 空頭
- HOLD：訊號不明確
```

測試輸入：

```
TSM 技術指標：
- 當前價：396.06
- MA20：374.03
- MA50：359.16
- RSI：62.25
- MACD：12.85
- MACD signal：10.58
- ma_trend：BULLISH
- macd_signal_type：BULLISH
```

確認回應格式穩定，且邏輯合理。

## 1.6 把驗證好的 Prompt 存進專案

在 AI Studio 試到滿意後，**把 prompt 存成檔案**，之後寫程式就 import 它，避免 prompt 散落在程式碼裡：

```
spec/
└── prompts/
    ├── market_analyst.md       ← 第一個 prompt
    └── trading_strategist.md   ← 第二個 prompt
```

> 本專案已建好這兩個檔案，內容是 AI Studio 驗證後的「正式版」prompt：  
> [`spec/prompts/market_analyst.md`](../spec/prompts/market_analyst.md)  
> [`spec/prompts/trading_strategist.md`](../spec/prompts/trading_strategist.md)

## 1.7 Phase 1 驗證

完成這個 Phase 你應該能：

- [ ] 在 AI Studio 跑 Market Analyst prompt，得到符合 schema 的 JSON
- [ ] 在 AI Studio 跑 Trading Strategist prompt，得到 BUY/SELL/HOLD 訊號
- [ ] 兩個 prompt 換不同股票測試 5 次，**所有回應的 JSON 格式都穩定**

如果有股票測出來格式跑掉（少欄位、多了不該有的內容），調整 system instruction 或 schema 再測。

## 為什麼這一步重要？

很多人直接跳進寫 ADK Agent，等寫到一半才發現 Prompt 根本得不到想要的回應，全部要重寫。**先用 AI Studio 把 Prompt 跟 schema 鎖定好，後面寫程式只是「執行」**，不會卡在 prompt 設計。

---

**下一步**：[`02-Pencil-UX.md`](./02-Pencil-UX.md) — 在 IDE 裡用 AI 設計 UI
