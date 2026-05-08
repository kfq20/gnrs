from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from paper.analysis.stats import spearman
from paper.common import RUNS_DIR, load_json, write_json


def collect_pairs(root: Path) -> list[dict[str, Any]]:
    pairs = []
    for path in root.glob("*.json"):
        item = load_json(path)
        if item.get("dry_run"):
            continue
        s_search = item.get("s_search") or {}
        s_eval = item.get("s_eval") or {}
        if s_search.get("total") is None or s_eval.get("mean") is None:
            continue
        pairs.append(
            {
                "path": str(path),
                "method": item.get("method"),
                "goal_id": item.get("goal_id"),
                "seed": item.get("seed"),
                "s_search_total": float(s_search["total"]),
                "s_eval_mean": float(s_eval["mean"]),
            }
        )
    return pairs


def validate(root: Path, threshold: float = 0.85) -> dict[str, Any]:
    pairs = collect_pairs(root)
    rho = spearman([row["s_search_total"] for row in pairs], [row["s_eval_mean"] for row in pairs])
    return {
        "runs": len(pairs),
        "rho_s_search_s_eval": rho,
        "threshold": threshold,
        "passes": rho is not None and rho <= threshold,
        "note": "rho is null when one metric is constant; run real evaluator calls before accepting the gate."
        if rho is None
        else "",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", default=str(RUNS_DIR / "dev"))
    parser.add_argument("--threshold", type=float, default=0.85)
    parser.add_argument("--out", default=str(RUNS_DIR / "dev_validation.json"))
    args = parser.parse_args()

    result = validate(Path(args.runs), threshold=args.threshold)
    write_json(args.out, result)
    print(result)


if __name__ == "__main__":
    main()
