import { useState } from "react";
import { AnalysisCard } from "../components/AnalysisCard";
import { StrategyCard } from "../components/StrategyCard";

interface AnalyzeResponse {
  ticker: string;
  market_analysis: any;
  trading_strategy: any;
}

export function Dashboard() {
  const [ticker, setTicker] = useState("TSM");
  const [data, setData] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function analyze() {
    setLoading(true);
    setError(null);
    setData(null);
    try {
      const r = await fetch(`/api/analyze/${ticker.toUpperCase()}`);
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const json = await r.json();
      setData(json);
    } catch (e: any) {
      setError(e.message ?? "未知錯誤");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <div className="header">
        <h1>StockPulse AI</h1>
        <span>ADK + LangGraph + A2A · Phase A</span>
      </div>

      <div className="search">
        <input
          value={ticker}
          onChange={(e) => setTicker(e.target.value)}
          placeholder="輸入股票代碼，例：TSM、AAPL、NVDA"
          onKeyDown={(e) => e.key === "Enter" && !loading && analyze()}
        />
        <button onClick={analyze} disabled={loading}>
          {loading ? "分析中…" : "AI 分析"}
        </button>
      </div>

      {loading && <p className="loading">兩個 Agent 透過 A2A 協作中，首次冷啟動約 10 秒…</p>}
      {error && <p className="error">分析失敗：{error}</p>}

      {data && (
        <div className="grid">
          <AnalysisCard data={data.market_analysis} />
          <StrategyCard data={data.trading_strategy} />
        </div>
      )}
    </div>
  );
}
