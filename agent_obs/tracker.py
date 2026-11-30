"""SQLite-backed telemetry tracker and production guardrails for AI agents."""

from contextlib import closing
from datetime import datetime, timezone
import sqlite3
from typing import Any, Dict, List, Optional

# Approximate USD per 1M tokens (input, output)
MODEL_PRICING_PER_1M = {
    "gemini-2.5-flash": (0.15, 0.60),
    "gemini-2.5-pro": (1.25, 5.00),
    "gpt-4o-mini": (0.15, 0.60),
    "claude-3-5-sonnet": (3.00, 15.00),
}


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    in_price, out_price = MODEL_PRICING_PER_1M.get(model, (0.50, 1.50))
    return round((prompt_tokens / 1_000_000) * in_price + (completion_tokens / 1_000_000) * out_price, 6)


def percentile(values: List[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((p / 100.0) * (len(ordered) - 1)))))
    return round(ordered[idx], 2)


class AgentTracker:
    def __init__(self, db_path: str = "agent_runs.db") -> None:
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    model TEXT NOT NULL,
                    prompt_tokens INTEGER NOT NULL,
                    completion_tokens INTEGER NOT NULL,
                    cost_usd REAL NOT NULL,
                    latency_ms REAL NOT NULL,
                    status TEXT NOT NULL,
                    error TEXT
                )
                """
            )

    def record_run(
        self,
        agent_name: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: float,
        status: str = "success",
        error: Optional[str] = None,
        cost_usd: Optional[float] = None,
    ) -> int:
        cost = cost_usd if cost_usd is not None else estimate_cost_usd(model, prompt_tokens, completion_tokens)
        ts = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as conn, conn:
            cur = conn.execute(
                """
                INSERT INTO runs (ts, agent_name, model, prompt_tokens, completion_tokens, cost_usd, latency_ms, status, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ts, agent_name, model, prompt_tokens, completion_tokens, cost, latency_ms, status, error),
            )
            return int(cur.lastrowid)

    def summary(self) -> Dict[str, Any]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT agent_name, model, prompt_tokens, completion_tokens, cost_usd, latency_ms, status FROM runs"
            ).fetchall()

        total = len(rows)
        if total == 0:
            return {
                "total_runs": 0,
                "error_rate": 0.0,
                "total_cost_usd": 0.0,
                "p50_latency_ms": 0.0,
                "p95_latency_ms": 0.0,
            }

        errors = sum(1 for r in rows if r[6] != "success")
        total_cost = round(sum(r[4] for r in rows), 6)
        latencies = [float(r[5]) for r in rows]
        return {
            "total_runs": total,
            "error_count": errors,
            "error_rate": round(errors / total, 4),
            "total_cost_usd": total_cost,
            "p50_latency_ms": percentile(latencies, 50),
            "p95_latency_ms": percentile(latencies, 95),
        }

    def evaluate_guardrails(
        self,
        max_p95_ms: float = 2500.0,
        max_error_rate: float = 0.05,
        max_total_cost_usd: float = 25.0,
    ) -> Dict[str, Any]:
        metrics = self.summary()
        alerts: List[str] = []
        if metrics["p95_latency_ms"] > max_p95_ms:
            alerts.append(f"p95 latency {metrics['p95_latency_ms']}ms exceeded threshold {max_p95_ms}ms")
        if metrics["error_rate"] > max_error_rate:
            alerts.append(f"error rate {metrics['error_rate']:.2%} exceeded threshold {max_error_rate:.2%}")
        if metrics["total_cost_usd"] > max_total_cost_usd:
            alerts.append(f"total cost ${metrics['total_cost_usd']} exceeded budget ${max_total_cost_usd}")
        return {"healthy": len(alerts) == 0, "alerts": alerts, "metrics": metrics}
