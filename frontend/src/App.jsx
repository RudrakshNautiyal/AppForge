import { useState, useRef } from "react";
import PipelineView from "./components/PipelineView";
import JsonOutput from "./components/JsonOutput";
import MetricsPanel from "./components/MetricsPanel";
import ExamplePrompts from "./components/ExamplePrompts";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function App() {
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState("output");
  const textareaRef = useRef(null);

  const handleGenerate = async () => {
    if (!prompt.trim() || loading) return;
    setLoading(true);
    setResult(null);
    setError(null);

    try {
      const res = await fetch(`${API_BASE}/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Generation failed");
      }

      const data = await res.json();
      setResult(data);
      setActiveTab("output");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) handleGenerate();
  };

  return (
    <div className="app-shell">
      {/* Header */}
      <header className="site-header">
        <div className="header-inner">
          <div className="logo-group">
            <span className="logo-icon">⚙</span>
            <span className="logo-text">AppForge</span>
            <span className="logo-tag">NL → App Compiler</span>
          </div>
          <nav className="header-nav">
            <a href={`${API_BASE}/docs`} target="_blank" rel="noreferrer">API Docs</a>
            <a href={`${API_BASE}/metrics`} target="_blank" rel="noreferrer">Metrics</a>
            <a href="https://github.com" target="_blank" rel="noreferrer">GitHub</a>
          </nav>
        </div>
      </header>

      <main className="main-content">
        {/* Hero */}
        <section className="hero">
          <h1 className="hero-title">
            Natural Language <span className="accent">→</span> App Config
          </h1>
          <p className="hero-sub">
            4-stage compiler pipeline · Validation + auto-repair · Execution-ready JSON
          </p>
        </section>

        {/* Input area */}
        <div className="input-card">
          <div className="input-label-row">
            <label htmlFor="prompt">Describe your application</label>
            <span className="hint">Ctrl+Enter to generate</span>
          </div>
          <textarea
            id="prompt"
            ref={textareaRef}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder='e.g. "Build a CRM with login, contacts, dashboard, role-based access for admins and sales reps, and Stripe payments for premium plans."'
            rows={4}
            disabled={loading}
          />
          <div className="input-footer">
            <ExamplePrompts onSelect={(p) => { setPrompt(p); textareaRef.current?.focus(); }} />
            <button
              className={`generate-btn ${loading ? "loading" : ""}`}
              onClick={handleGenerate}
              disabled={!prompt.trim() || loading}
            >
              {loading ? (
                <><span className="spinner" /> Compiling…</>
              ) : (
                <><span>⚡</span> Generate Config</>
              )}
            </button>
          </div>
        </div>

        {/* Pipeline status — always visible while loading or after */}
        {(loading || result) && (
          <PipelineView loading={loading} result={result} />
        )}

        {/* Error state */}
        {error && (
          <div className="error-box">
            <strong>⚠ Generation Error</strong>
            <p>{error}</p>
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="results-section">
            {/* Stats bar */}
            <div className="stats-bar">
              <div className="stat">
                <span className="stat-val">{result.metrics?.latency_seconds}s</span>
                <span className="stat-label">Latency</span>
              </div>
              <div className="stat">
                <span className="stat-val">{result.metrics?.retries || 0}</span>
                <span className="stat-label">Repairs</span>
              </div>
              <div className="stat">
                <span className="stat-val">{result.assumptions?.length || 0}</span>
                <span className="stat-label">Assumptions</span>
              </div>
              <div className="stat">
                <span className={`stat-val ${result.errors?.length ? "err" : "ok"}`}>
                  {result.errors?.length ? `${result.errors.length} issues` : "✓ Valid"}
                </span>
                <span className="stat-label">Validation</span>
              </div>
            </div>

            {/* Tabs */}
            <div className="tabs">
              {["output", "pipeline", "assumptions", "metrics"].map((t) => (
                <button
                  key={t}
                  className={`tab-btn ${activeTab === t ? "active" : ""}`}
                  onClick={() => setActiveTab(t)}
                >
                  {t.charAt(0).toUpperCase() + t.slice(1)}
                </button>
              ))}
            </div>

            <div className="tab-content">
              {activeTab === "output" && (
                <JsonOutput data={result.final_config} />
              )}
              {activeTab === "pipeline" && (
                <div className="pipeline-stages">
                  {Object.entries(result.stages || {}).map(([stage, data]) => (
                    <div key={stage} className="stage-block">
                      <div className="stage-title">{stage.replace(/_/g, " ").toUpperCase()}</div>
                      <JsonOutput data={data} compact />
                    </div>
                  ))}
                </div>
              )}
              {activeTab === "assumptions" && (
                <div className="assumptions-list">
                  <h3>Assumptions Made</h3>
                  {result.assumptions?.length ? (
                    <ul>
                      {result.assumptions.map((a, i) => (
                        <li key={i}>{a}</li>
                      ))}
                    </ul>
                  ) : <p className="muted">No assumptions were needed.</p>}

                  {result.errors?.length > 0 && (
                    <>
                      <h3 style={{ marginTop: "1.5rem" }}>Validation Issues (Auto-Repaired)</h3>
                      <ul className="error-list">
                        {result.errors.map((e, i) => (
                          <li key={i}>{e}</li>
                        ))}
                      </ul>
                    </>
                  )}
                </div>
              )}
              {activeTab === "metrics" && (
                <MetricsPanel apiBase={API_BASE} />
              )}
            </div>
          </div>
        )}
      </main>

      <footer className="site-footer">
        <p>AppForge — AI Engineer Internship Demo · 4-stage NL→Config Compiler</p>
      </footer>
    </div>
  );
}
