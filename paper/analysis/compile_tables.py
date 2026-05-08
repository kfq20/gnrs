from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from paper.common import RUNS_DIR, load_json, write_json


def collect(root: Path) -> list[dict[str, Any]]:
    rows = []
    for path in root.glob("**/*.json"):
        try:
            item = load_json(path)
        except Exception:
            continue
        if "method" in item and "goal_id" in item:
            rows.append(item)
    return rows


def summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_method: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_method[str(row.get("method"))].append(row)
    table = []
    for method, items in sorted(by_method.items()):
        eval_means = [float(item.get("s_eval", {}).get("mean")) for item in items if item.get("s_eval", {}).get("mean") is not None]
        search_totals = [float(item.get("s_search", {}).get("total")) for item in items if item.get("s_search", {}).get("total") is not None]
        hard_ok = [1.0 if item.get("s_search", {}).get("hard_constraints_ok") else 0.0 for item in items if item.get("s_search")]
        table.append(
            {
                "method": method,
                "runs": len(items),
                "s_eval_mean": mean(eval_means) if eval_means else None,
                "s_search_total": mean(search_totals) if search_totals else None,
                "hard_ok_rate": mean(hard_ok) if hard_ok else None,
            }
        )
    return table


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = ["method", "runs", "s_eval_mean", "s_search_total", "hard_ok_rate"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", default=str(RUNS_DIR))
    parser.add_argument("--out-json", default=str(RUNS_DIR / "tables_summary.json"))
    parser.add_argument("--out-csv", default=str(RUNS_DIR / "main_table.csv"))
    args = parser.parse_args()

    table = summarize(collect(Path(args.runs)))
    write_json(args.out_json, {"main_table": table})
    write_csv(Path(args.out_csv), table)
    print(f"Wrote {args.out_json} and {args.out_csv}")


if __name__ == "__main__":
    main()

