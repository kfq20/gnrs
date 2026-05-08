from __future__ import annotations

import argparse
from pathlib import Path

from paper.utils.cost_tracker import CostTracker, DEFAULT_DB


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=str(DEFAULT_DB))
    args = parser.parse_args()

    tracker = CostTracker(Path(args.db))
    print(f"Cost DB: {tracker.db_path}")
    print(f"Total: ${tracker.total_cost():.4f}")
    print()
    print(f"{'experiment':<16} {'role':<16} {'model':<18} {'calls':>7} {'in_tok':>10} {'out_tok':>10} {'cost':>10}")
    print("-" * 96)
    for row in tracker.summary():
        print(
            f"{str(row['experiment']):<16} {str(row['role']):<16} {str(row['model']):<18} "
            f"{int(row['calls'] or 0):>7} {int(row['input_tokens'] or 0):>10} "
            f"{int(row['output_tokens'] or 0):>10} ${float(row['cost_usd'] or 0.0):>9.4f}"
        )


if __name__ == "__main__":
    main()

