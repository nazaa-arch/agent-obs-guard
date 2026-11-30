"""Lightweight local HTTP dashboard for agent-obs-guard."""

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

from agent_obs.tracker import AgentTracker

HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>agent-obs-guard Dashboard</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 820px; margin: 2rem auto; padding: 0 1rem; background: #0f172a; color: #e2e8f0; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 1rem; margin: 1.5rem 0; }
    .card { background: #1e293b; border-radius: 10px; padding: 1rem; border: 1px solid #334155; }
    .label { font-size: 0.8rem; color: #94a3b8; }
    .val { font-size: 1.5rem; font-weight: 700; margin-top: 0.25rem; }
    .ok { color: #4ade80; } .warn { color: #f87171; }
  </style>
</head>
<body>
  <h1>agent-obs-guard</h1>
  <div id="status">Loading...</div>
  <div class="grid" id="metrics"></div>
  <script>
    fetch('/api/health').then(r => r.json()).then(d => {
      const m = d.metrics;
      document.getElementById('status').innerHTML = d.healthy
        ? '<p class="ok">Status: HEALTHY (all guardrails passing)</p>'
        : '<p class="warn">Status: ALERT - ' + d.alerts.join(' | ') + '</p>';
      const items = [
        ['Total Runs', m.total_runs],
        ['Error Rate', (m.error_rate * 100).toFixed(2) + '%'],
        ['Total Cost', '$' + m.total_cost_usd.toFixed(6)],
        ['p50 Latency', m.p50_latency_ms + ' ms'],
        ['p95 Latency', m.p95_latency_ms + ' ms']
      ];
      document.getElementById('metrics').innerHTML = items.map(
        ([k, v]) => `<div class="card"><div class="label">${k}</div><div class="val">${v}</div></div>`
      ).join('');
    });
  </script>
</body>
</html>
"""


def run_server(db_path: str, port: int) -> None:
    tracker = AgentTracker(db_path)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/api/health":
                body = json.dumps(tracker.evaluate_guardrails()).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
            else:
                body = HTML_TEMPLATE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

    print(f"agent-obs-guard dashboard running at http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="agent_runs.db")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    run_server(args.db, args.port)
