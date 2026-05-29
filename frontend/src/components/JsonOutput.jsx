import { useState } from "react";

export default function JsonOutput({ data, compact = false }) {
  const [copied, setCopied] = useState(false);
  const [collapsed, setCollapsed] = useState({});

  const json = JSON.stringify(data, null, compact ? 1 : 2);

  const copy = () => {
    navigator.clipboard.writeText(json);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const download = () => {
    const blob = new Blob([json], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "appforge_config.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!data) return null;

  return (
    <div className="json-viewer">
      {!compact && (
        <div className="json-toolbar">
          <span className="json-bytes">{(json.length / 1024).toFixed(1)} KB</span>
          <button className="tool-btn" onClick={copy}>{copied ? "✓ Copied!" : "⎘ Copy"}</button>
          <button className="tool-btn" onClick={download}>↓ Download JSON</button>
        </div>
      )}
      <pre className={`json-pre ${compact ? "compact" : ""}`}>
        <code>{json}</code>
      </pre>
    </div>
  );
}
