interface Props { data: any }

export function StrategyCard({ data }: Props) {
  if (!data) return null;
  if (data.raw) {
    return (
      <section>
        <h2>Trading Strategy (LangGraph)</h2>
        <pre>{data.raw}</pre>
      </section>
    );
  }
  // backend 回的結構是 { ticker, indicators, strategy, risk }
  const strategy = data.strategy ?? {};
  const risk = data.risk ?? {};
  const signal = strategy.signal ?? "HOLD";
  return (
    <section>
      <h2>Trading Strategy (LangGraph)</h2>
      <div className="kv">
        <span>訊號</span>
        <span><span className={`badge ${signal}`}>{signal}</span></span>
        <span>信心度</span><span>{strategy.confidence_score ?? "—"} %</span>
        <span>建議進場</span><span>{strategy.entry_price ?? "—"}</span>
        <span>止損</span><span>{strategy.stop_loss ?? "—"}</span>
        <span>止盈</span><span>{strategy.take_profit ?? "—"}</span>
        <span>風險等級</span>
        <span><span className={`badge ${risk.risk_level}`}>{risk.risk_level ?? "—"}</span></span>
        <span>建議部位</span><span>{risk.position_size_pct ?? "—"} %</span>
      </div>
      <p style={{ marginTop: 12, lineHeight: 1.6 }}>{strategy.technical_summary}</p>
      <p style={{ marginTop: 8, color: "#9aa3bd" }}>{strategy.reasoning}</p>
      {risk.warnings && (
        <p style={{ marginTop: 8, color: "#facc15", fontSize: 13 }}>⚠ {risk.warnings}</p>
      )}
    </section>
  );
}
