import { useState, useEffect } from "react";

export default function MetricsPanel({ apiBase }) {
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${apiBase}/metrics`)
      .then((r) => r.json())
      .then(setMetrics)
      .catch(() => setMetrics({ error: "Could not load metrics" }))
      .finally(() => setLoading(false));
  }, [apiBase]);

  if (loading) return <div className="muted">Loading metrics…</div>;
  if (!metrics || metrics.error) return <div className="muted">{metrics?.error || "No metrics"}</div>;

  return (
    <div className="metrics-panel">
      <h3>Live Session Metrics</h3>
      <div className="metrics-grid">
        <MetricCard label="Total Requests" value={metrics.total_requests} />
        <MetricCard label="Success Rate" value={metrics.success_rate} highlight />
        <MetricCard label="Avg Latency" value={`${metrics.avg_latency_seconds}s`} />
        <MetricCard label="Avg Retries" value={metrics.avg_retries_per_request} />
      </div>

      {metrics.top_failure_types?.length > 0 && (
        <div className="failure-types">
          <h4>Top Failure Types</h4>
          <ul>
            {metrics.top_failure_types.map(([type, count], i) => (
              <li key={i}>
                <span className="failure-msg">{type.slice(0, 80)}</span>
                <span className="failure-count">×{count}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {metrics.recent_requests?.length > 0 && (
        <div className="recent-requests">
          <h4>Recent Requests</h4>
          <table>
            <thead>
              <tr><th>Prompt</th><th>Latency</th><th>Retries</th><th>Status</th></tr>
            </thead>
            <tbody>
              {metrics.recent_requests.map((r, i) => (
                <tr key={i}>
                  <td>{r.prompt_preview}</td>
                  <td>{r.latency_seconds}s</td>
                  <td>{r.retries}</td>
                  <td className={r.success ? "ok" : "err"}>{r.success ? "✓" : "✗"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function MetricCard({ label, value, highlight }) {
  return (
    <div className={`metric-card ${highlight ? "highlight" : ""}`}>
      <div className="metric-val">{value}</div>
      <div className="metric-label">{label}</div>
    </div>
  );
}
