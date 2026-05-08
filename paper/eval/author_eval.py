from __future__ import annotations

import argparse
import random
from pathlib import Path
from typing import Any

from paper.common import RUNS_DIR, load_json, write_json


def collect_runs(root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in root.glob("**/*.json"):
        try:
            item = load_json(path)
        except Exception:
            continue
        if "nl_clause" in item and "goal" in item:
            rows.append({"path": str(path), "method": item.get("method"), "goal_id": item.get("goal_id"), "goal": item["goal"], "nl_clause": item["nl_clause"]})
    return rows


def sample_pairs(rows: list[dict[str, Any]], *, n: int, seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    by_method: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_method.setdefault(str(row.get("method")), []).append(row)
    sampled: list[dict[str, Any]] = []
    per_method = max(1, n // max(1, len(by_method)))
    for method, items in sorted(by_method.items()):
        rng.shuffle(items)
        sampled.extend(items[:per_method])
    if len(sampled) < n:
        remaining = [row for row in rows if row not in sampled]
        rng.shuffle(remaining)
        sampled.extend(remaining[: n - len(sampled)])
    rng.shuffle(sampled)
    for idx, row in enumerate(sampled[:n], start=1):
        row["eval_id"] = f"author-{idx:03d}"
        row.pop("method", None)
        row.pop("path", None)
    return sampled[:n]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", default=str(RUNS_DIR / "main"))
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--out", default=str(RUNS_DIR / "author_eval_sample.json"))
    parser.add_argument("--interactive", action="store_true")
    args = parser.parse_args()

    rows = sample_pairs(collect_runs(Path(args.runs)), n=args.n, seed=args.seed)
    if not args.interactive:
        write_json(args.out, {"items": rows, "rubric": ["specificity", "executability", "fluency", "professional_readability", "faithfulness"]})
        print(f"Wrote blind author-eval sample to {args.out}")
        return

    scored = []
    for row in rows:
        print("\n" + "=" * 80)
        print(row["eval_id"])
        print(row["goal"].get("intent", ""))
        print("\n" + row["nl_clause"])
        scores = {}
        for dim in ("specificity", "executability", "fluency", "professional_readability", "faithfulness"):
            while True:
                raw = input(f"{dim} [1-5]: ").strip()
                if raw in {"1", "2", "3", "4", "5"}:
                    scores[dim] = int(raw)
                    break
        row["author_scores"] = scores
        row["author_mean"] = sum(scores.values()) / len(scores)
        scored.append(row)
    write_json(args.out, {"items": scored})


if __name__ == "__main__":
    main()

