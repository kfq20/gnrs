from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from paper.common import PAPER_DIR


DEFAULT_DB = PAPER_DIR / "runs" / "cost.sqlite"

MODEL_PRICES_PER_MILLION = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "gpt-5.1": (3.00, 15.00),
    "gpt-5": (3.00, 15.00),
}


@dataclass(frozen=True)
class CostRecord:
    experiment: str
    method: str
    goal_id: str
    seed: int | None
    model: str
    prompt_version: str
    role: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: int
    status: str
    error: str = ""


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    in_price, out_price = MODEL_PRICES_PER_MILLION.get(model, MODEL_PRICES_PER_MILLION["gpt-4o-mini"])
    return (input_tokens / 1_000_000.0) * in_price + (output_tokens / 1_000_000.0) * out_price


class CostTracker:
    def __init__(self, db_path: str | Path = DEFAULT_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS calls (
                    id INTEGER PRIMARY KEY,
                    timestamp TEXT,
                    experiment TEXT,
                    method TEXT,
                    goal_id TEXT,
                    seed INTEGER,
                    model TEXT,
                    prompt_version TEXT,
                    role TEXT,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    cost_usd REAL,
                    latency_ms INTEGER,
                    status TEXT,
                    error TEXT
                )
                """
            )
            conn.commit()

    def log(self, record: CostRecord) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO calls (
                    timestamp, experiment, method, goal_id, seed, model, prompt_version,
                    role, input_tokens, output_tokens, cost_usd, latency_ms, status, error
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    record.experiment,
                    record.method,
                    record.goal_id,
                    record.seed,
                    record.model,
                    record.prompt_version,
                    record.role,
                    record.input_tokens,
                    record.output_tokens,
                    record.cost_usd,
                    record.latency_ms,
                    record.status,
                    record.error,
                ),
            )
            conn.commit()

    def summary(self) -> list[Mapping[str, object]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT experiment, role, model, COUNT(*) AS calls,
                       SUM(input_tokens) AS input_tokens,
                       SUM(output_tokens) AS output_tokens,
                       SUM(cost_usd) AS cost_usd
                FROM calls
                GROUP BY experiment, role, model
                ORDER BY experiment, role, model
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def total_cost(self) -> float:
        with sqlite3.connect(self.db_path) as conn:
            value = conn.execute("SELECT COALESCE(SUM(cost_usd), 0.0) FROM calls").fetchone()[0]
        return float(value)

