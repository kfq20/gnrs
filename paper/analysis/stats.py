from __future__ import annotations

import math
import random
from collections import defaultdict
from typing import Sequence


def _ranks(values: Sequence[float]) -> list[float]:
    indexed = sorted(enumerate(values), key=lambda item: item[1])
    ranks = [0.0] * len(values)
    groups: dict[float, list[int]] = defaultdict(list)
    for pos, (_, value) in enumerate(indexed, start=1):
        groups[value].append(pos)
    for idx, value in enumerate(values):
        positions = groups[value]
        ranks[idx] = sum(positions) / len(positions)
    return ranks


def pearson(x: Sequence[float], y: Sequence[float]) -> float | None:
    if len(x) != len(y) or len(x) < 2:
        return None
    x_mean = sum(x) / len(x)
    y_mean = sum(y) / len(y)
    x_dev = [value - x_mean for value in x]
    y_dev = [value - y_mean for value in y]
    denom = math.sqrt(sum(value * value for value in x_dev) * sum(value * value for value in y_dev))
    if denom == 0:
        return None
    return sum(a * b for a, b in zip(x_dev, y_dev)) / denom


def spearman(x: Sequence[float], y: Sequence[float]) -> float | None:
    if len(x) != len(y) or len(x) < 2:
        return None
    return pearson(_ranks(x), _ranks(y))


def paired_bootstrap_delta(
    lhs: Sequence[float],
    rhs: Sequence[float],
    *,
    samples: int = 1000,
    seed: int = 17,
) -> dict[str, float]:
    if len(lhs) != len(rhs) or not lhs:
        raise ValueError("Paired bootstrap requires equal non-empty sequences")
    rng = random.Random(seed)
    n = len(lhs)
    deltas = []
    for _ in range(samples):
        indices = [rng.randrange(n) for _ in range(n)]
        deltas.append(sum(lhs[i] - rhs[i] for i in indices) / n)
    deltas.sort()
    p_left = sum(1 for value in deltas if value <= 0) / samples
    p_right = sum(1 for value in deltas if value >= 0) / samples
    return {
        "delta": sum(a - b for a, b in zip(lhs, rhs)) / n,
        "ci_low": deltas[int(0.025 * (samples - 1))],
        "ci_high": deltas[int(0.975 * (samples - 1))],
        "p_two_sided": min(1.0, 2 * min(p_left, p_right)),
    }

