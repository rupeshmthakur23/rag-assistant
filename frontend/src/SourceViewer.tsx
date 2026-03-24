import React from "react";
import type { Source } from "./types";

interface Props {
  sources: Source[];
}

export default function SourceViewer({ sources }: Props) {
  if (!sources.length) return null;

  return (
    <div style={styles.container}>
      <div style={styles.label}>Retrieved Sources</div>
      {sources.map((s, i) => (
        <div key={i} style={styles.card}>
          <div style={styles.header}>
            <span style={styles.file}>{s.source}</span>
            <span style={styles.meta}>
              chunk {s.chunk_id} · L2 {s.score.toFixed(3)}
            </span>
          </div>
          <div style={styles.preview}>{s.text_preview}</div>
        </div>
      ))}
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    marginTop: 8,
    display: "flex",
    flexDirection: "column",
    gap: 6,
  },
  label: {
    fontFamily: "'DM Mono', monospace",
    fontSize: 11,
    textTransform: "uppercase" as const,
    letterSpacing: "0.08em",
    color: "var(--text-tertiary)",
    marginBottom: 2,
  },
  card: {
    background: "var(--surface-2)",
    border: "1px solid var(--border)",
    borderRadius: 8,
    padding: "10px 12px",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 6,
  },
  file: {
    fontFamily: "'DM Mono', monospace",
    fontSize: 12,
    fontWeight: 500,
    color: "var(--accent)",
  },
  meta: {
    fontFamily: "'DM Mono', monospace",
    fontSize: 11,
    color: "var(--text-tertiary)",
  },
  preview: {
    fontSize: 13,
    lineHeight: 1.5,
    color: "var(--text-secondary)",
    whiteSpace: "pre-wrap" as const,
  },
};
