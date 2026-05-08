interface Props { data: any }

export function AnalysisCard({ data }: Props) {
  if (!data) return null;
  if (data.raw) {
    return (
      <section>
        <h2>Market Analysis (ADK)</h2>
        <pre>{data.raw}</pre>
      </section>
    );
  }
  return (
    <section>
      <h2>Market Analysis (ADK)</h2>
      <div className="kv">
        <span>公司</span><span>{data.company_name ?? "—"}</span>
        <span>健康度</span><span>{data.health_score ?? "—"} / 10</span>
        <span>風險等級</span>
        <span><span className={`badge ${data.risk_level}`}>{data.risk_level ?? "—"}</span></span>
        <span>PE</span><span>{data.fundamentals?.pe_ratio ?? "—"}</span>
        <span>殖利率</span><span>{data.fundamentals?.dividend_yield ?? "—"}</span>
        <span>3 月漲跌</span><span>{data.fundamentals?.price_change_3mo_pct?.toFixed?.(2) ?? "—"}%</span>
      </div>
      <p style={{ marginTop: 12, lineHeight: 1.6 }}>{data.market_summary}</p>
      <p style={{ marginTop: 8, color: "#9aa3bd" }}>{data.recommendation}</p>
    </section>
  );
}
