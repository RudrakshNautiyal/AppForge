const STAGES = [
  { key: "intent", label: "Intent Extraction", icon: "🔍", desc: "Parse natural language → structured intent" },
  { key: "design", label: "System Design", icon: "🏗", desc: "Entities, flows, roles, API surface" },
  { key: "schemas", label: "Schema Generation", icon: "📐", desc: "UI · API · DB · Auth schemas" },
  { key: "refined", label: "Refinement + Repair", icon: "🔧", desc: "Cross-layer consistency + auto-fix" },
];

export default function PipelineView({ loading, result }) {
  const doneStages = result ? Object.keys(result.stages || {}) : [];

  const getStatus = (key) => {
    if (!loading && !result) return "idle";
    if (result && doneStages.includes(key)) return "done";
    if (loading) {
      // Simulate progressive completion based on known stage order
      const idx = STAGES.findIndex((s) => s.key === key);
      const doneCount = doneStages.length;
      if (idx < doneCount) return "done";
      if (idx === doneCount) return "running";
      return "pending";
    }
    return "idle";
  };

  return (
    <div className="pipeline-view">
      <div className="pipeline-track">
        {STAGES.map((stage, i) => {
          const status = getStatus(stage.key);
          return (
            <div key={stage.key} className={`pipeline-node ${status}`}>
              <div className="node-icon">{stage.icon}</div>
              <div className="node-body">
                <div className="node-label">{stage.label}</div>
                <div className="node-desc">{stage.desc}</div>
              </div>
              <div className={`node-badge ${status}`}>
                {status === "done" && "✓"}
                {status === "running" && <span className="dot-spin" />}
                {status === "pending" && "○"}
              </div>
              {i < STAGES.length - 1 && <div className={`node-arrow ${status === "done" ? "done" : ""}`}>→</div>}
            </div>
          );
        })}
      </div>
    </div>
  );
}
