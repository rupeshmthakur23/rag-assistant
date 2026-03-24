import React, { useEffect, useState } from "react";
import ChatInterface from "./ChatInterface";
import { checkHealth } from "./api";
import type { HealthResponse } from "./types";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    checkHealth()
      .then(setHealth)
      .catch(() => setError("Cannot reach backend at localhost:8000"));
  }, []);

  return (
    <>
      <style>{globalCSS}</style>
      <div style={styles.shell}>
        {/* Sidebar */}
        <aside style={styles.sidebar}>
          <div style={styles.logo}>⟐</div>
          <h1 style={styles.title}>RAG Assistant</h1>
          <p style={styles.subtitle}>
            Retrieval-augmented generation with evaluation metrics
          </p>

          <div style={styles.statusBlock}>
            <div style={styles.statusLabel}>System Status</div>
            {error ? (
              <div style={{ ...styles.badge, background: "#c0392b" }}>
                Offline
              </div>
            ) : health ? (
              <>
                <div
                  style={{
                    ...styles.badge,
                    background: health.index_ready ? "#27ae60" : "#f39c12",
                  }}
                >
                  {health.index_ready ? "Ready" : "No Index"}
                </div>
                <div style={styles.statRow}>
                  <span>Backend</span>
                  <span style={styles.statValue}>{health.backend}</span>
                </div>
                <div style={styles.statRow}>
                  <span>Chunks</span>
                  <span style={styles.statValue}>
                    {health.num_chunks.toLocaleString()}
                  </span>
                </div>
              </>
            ) : (
              <div style={styles.badge}>Connecting…</div>
            )}
          </div>

          <div style={styles.sidebarFooter}>
            <a
              href="http://localhost:8000/docs"
              target="_blank"
              rel="noreferrer"
              style={styles.footerLink}
            >
              API Docs ↗
            </a>
          </div>
        </aside>

        {/* Main chat area */}
        <main style={styles.main}>
          <ChatInterface />
        </main>
      </div>
    </>
  );
}

const globalCSS = `
  :root {
    --bg: #0e0f11;
    --surface: #16171b;
    --surface-2: #1c1d22;
    --border: #2a2b31;
    --text-primary: #e8e6e3;
    --text-secondary: #a09d98;
    --text-tertiary: #6b6862;
    --accent: #c45d3e;
    --accent-hover: #d4714f;
  }

  *, *::before, *::after {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
  }

  html, body, #root {
    height: 100%;
    background: var(--bg);
    color: var(--text-primary);
    font-family: 'DM Sans', sans-serif;
    -webkit-font-smoothing: antialiased;
  }

  ::selection {
    background: var(--accent);
    color: #fff;
  }

  input:focus {
    border-color: var(--accent) !important;
  }

  @keyframes pulse {
    0% { opacity: 0.3; transform: scale(0.85); }
    100% { opacity: 1; transform: scale(1); }
  }

  /* Scrollbar */
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb {
    background: var(--border);
    border-radius: 3px;
  }
`;

const styles: Record<string, React.CSSProperties> = {
  shell: {
    display: "flex",
    height: "100%",
  },
  sidebar: {
    width: 260,
    flexShrink: 0,
    background: "var(--surface)",
    borderRight: "1px solid var(--border)",
    padding: "32px 24px",
    display: "flex",
    flexDirection: "column",
  },
  logo: {
    fontFamily: "'Instrument Serif', serif",
    fontSize: 36,
    color: "var(--accent)",
    marginBottom: 12,
  },
  title: {
    fontFamily: "'Instrument Serif', serif",
    fontSize: 22,
    fontWeight: 400,
    color: "var(--text-primary)",
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 13,
    color: "var(--text-tertiary)",
    lineHeight: 1.5,
    marginBottom: 32,
  },
  statusBlock: {
    display: "flex",
    flexDirection: "column",
    gap: 10,
  },
  statusLabel: {
    fontFamily: "'DM Mono', monospace",
    fontSize: 11,
    textTransform: "uppercase" as const,
    letterSpacing: "0.08em",
    color: "var(--text-tertiary)",
  },
  badge: {
    display: "inline-block",
    fontFamily: "'DM Mono', monospace",
    fontSize: 12,
    padding: "4px 10px",
    borderRadius: 6,
    color: "#fff",
    background: "#6b6862",
    width: "fit-content",
  },
  statRow: {
    display: "flex",
    justifyContent: "space-between",
    fontSize: 13,
    color: "var(--text-secondary)",
  },
  statValue: {
    fontFamily: "'DM Mono', monospace",
    color: "var(--text-primary)",
  },
  sidebarFooter: {
    marginTop: "auto",
    paddingTop: 24,
    borderTop: "1px solid var(--border)",
  },
  footerLink: {
    fontFamily: "'DM Mono', monospace",
    fontSize: 12,
    color: "var(--text-tertiary)",
    textDecoration: "none",
  },
  main: {
    flex: 1,
    padding: "0 32px 24px",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
  },
};
