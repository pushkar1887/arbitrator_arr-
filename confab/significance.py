from __future__ import annotations

import random
import statistics
from math import comb


def paired_bootstrap_delta(
    system_a_scores: list[float],
    system_b_scores: list[float],
    n_boot: int = 10000,
    seed: int = 0,
) -> dict[str, float]:
    if len(system_a_scores) != len(system_b_scores):
        raise ValueError("Paired bootstrap requires equal-length score lists.")
    if not system_a_scores:
        raise ValueError("Paired bootstrap requires at least one paired score.")
    rng = random.Random(seed)
    n = len(system_a_scores)
    deltas: list[float] = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        a = statistics.mean(system_a_scores[i] for i in idx)
        b = statistics.mean(system_b_scores[i] for i in idx)
        deltas.append(a - b)
    deltas.sort()
    return {
        "delta_mean": statistics.mean(deltas),
        "ci_low": deltas[int(0.025 * (len(deltas) - 1))],
        "ci_high": deltas[int(0.975 * (len(deltas) - 1))],
    }


def mcnemar_exact(system_a_scores: list[int], system_b_scores: list[int]) -> dict[str, float | int]:
    if len(system_a_scores) != len(system_b_scores):
        raise ValueError("McNemar requires equal-length paired score lists.")
    b01 = sum(1 for a, b in zip(system_a_scores, system_b_scores) if a == 0 and b == 1)
    b10 = sum(1 for a, b in zip(system_a_scores, system_b_scores) if a == 1 and b == 0)
    n = b01 + b10
    if n == 0:
        return {"b01_a_wrong_b_right": 0, "b10_a_right_b_wrong": 0, "p_value": 1.0}
    # Exact integer arithmetic: comb(n, k) * 0.5**n overflows/underflows for n > ~1000
    # discordant pairs; int/int true division is correctly rounded for any size.
    tail = sum(comb(n, k) for k in range(0, min(b01, b10) + 1)) / (2**n)
    return {
        "b01_a_wrong_b_right": b01,
        "b10_a_right_b_wrong": b10,
        "p_value": min(1.0, 2 * tail),
    }


def paired_bootstrap_cost_delta(
    system_a_costs: list[float],
    system_b_costs: list[float],
    n_boot: int = 10000,
    seed: int = 0,
) -> dict[str, float]:
    return paired_bootstrap_delta(system_a_costs, system_b_costs, n_boot=n_boot, seed=seed)


def paired_bootstrap_ratio_delta(
    system_a_scores: list[float],
    system_a_costs: list[float],
    system_b_scores: list[float],
    system_b_costs: list[float],
    n_boot: int = 10000,
    seed: int = 0,
) -> dict[str, float]:
    lengths = {len(system_a_scores), len(system_a_costs), len(system_b_scores), len(system_b_costs)}
    if len(lengths) != 1:
        raise ValueError("Paired ratio bootstrap requires equal-length inputs.")
    n = len(system_a_scores)
    if n == 0:
        raise ValueError("Paired ratio bootstrap requires at least one pair.")
    rng = random.Random(seed)
    deltas: list[float] = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        a_score = sum(system_a_scores[i] for i in idx)
        b_score = sum(system_b_scores[i] for i in idx)
        a_cost = sum(system_a_costs[i] for i in idx)
        b_cost = sum(system_b_costs[i] for i in idx)
        a_ratio = a_cost / a_score if a_score else float("inf")
        b_ratio = b_cost / b_score if b_score else float("inf")
        if a_ratio == float("inf") or b_ratio == float("inf"):
            continue
        deltas.append(a_ratio - b_ratio)
    if not deltas:
        raise ValueError("No finite bootstrap ratios.")
    deltas.sort()
    return {
        "delta_mean": statistics.mean(deltas),
        "ci_low": deltas[int(0.025 * (len(deltas) - 1))],
        "ci_high": deltas[int(0.975 * (len(deltas) - 1))],
    }


def holm_bonferroni(p_values: list[float], alpha: float = 0.05) -> list[dict[str, float | bool | int]]:
    indexed = sorted(enumerate(p_values), key=lambda item: item[1])
    m = len(indexed)
    adjusted = [0.0] * m
    rejected = [False] * m
    running_max = 0.0
    for rank, (idx, p_value) in enumerate(indexed, start=1):
        adj = min(1.0, (m - rank + 1) * float(p_value))
        running_max = max(running_max, adj)
        adjusted[idx] = running_max
        # Step-down: once a hypothesis fails, every larger p-value fails too. Testing each
        # rank independently (p <= alpha/(m-rank+1)) can reject after a failure, e.g.
        # p = [0.02, 0.03, 0.04] would reject the third. The running-max adjusted p
        # encodes the step-down exactly, so the decision must come from it.
        rejected[idx] = running_max <= alpha
    return [
        {"index": idx, "p_value": float(p), "holm_adjusted_p": adjusted[idx], "holm_reject": rejected[idx]}
        for idx, p in enumerate(p_values)
    ]
