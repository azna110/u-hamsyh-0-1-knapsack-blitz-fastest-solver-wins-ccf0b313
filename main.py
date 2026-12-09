#!/usr/bin/env python3
"""Exact 0/1 knapsack solver (Python 3.13, stdlib only, no network).

Reads the batch from /input/<id>.in and writes one optimal value per
case to /output/<id>.out.

Per case the solver picks the cheapest exact method the case's bounds
allow (RULES.txt guarantees at least one applies):

  * every usable item fits          -> sum of values
  * n * W <= 2_000_000              -> DP over capacities
  * n * total_value <= 2_000_000    -> DP over values
  * n <= 30                         -> meet in the middle
  * otherwise                       -> Pareto-frontier DP (safety net)
"""
import os
from bisect import bisect_right

INF = 10 ** 30


def dp_weight(items, W):
    """Max value with capacity W. items: (weight, value), all usable."""
    dp = [0] * (W + 1)
    for w, v in items:
        # dp[c] = max(dp[c], dp[c - w] + v) for c >= w; the slice on the
        # right is copied before assignment, so this is the 0/1 update.
        dp[w:] = list(map(max, dp[w:], map(v.__add__, dp)))
    return dp[W]


def dp_value(items, W, total_v):
    """Max value with capacity W via min-weight-per-value DP."""
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = list(map(min, dp[v:], map(w.__add__, dp)))
    # Values are feasible exactly when their cheapest weight fits; the
    # largest feasible value is the answer (list comp beats a loop here).
    feasible = [val for val, wt in enumerate(dp) if wt <= W]
    return feasible[-1] if feasible else 0


def _subsets(items):
    """All (weight, value) subset sums of items, pruned to Pareto-optimal."""
    pairs = [(0, 0)]
    for w, v in items:
        pairs += [(a + w, b + v) for a, b in pairs]
    pairs.sort()
    pruned = []
    best_v = -1
    for w, v in pairs:
        if v > best_v:
            pruned.append((w, v))
            best_v = v
    return pruned


def meet_in_middle(items, W):
    """Exact solver for n <= 30: split, enumerate, prune, binary search."""
    half = len(items) // 2
    left = _subsets(items[:half])
    right = _subsets(items[half:])
    left_w = [w for w, _ in left]
    left_v = [v for _, v in left]
    best = 0
    for w, v in right:
        if w > W:
            continue
        i = bisect_right(left_w, W - w) - 1
        if i >= 0:
            total = v + left_v[i]
            if total > best:
                best = total
    return best


def pareto(items, W):
    """Pareto-frontier DP: list of (weight, value) pairs no other beats."""
    frontier = [(0, 0)]
    for w, v in items:
        merged = frontier + [(a + w, b + v) for a, b in frontier
                             if a + w <= W]
        merged.sort()
        kept = []
        best_v = -1
        for a, b in merged:
            if b > best_v:
                kept.append((a, b))
                best_v = b
        frontier = kept
    return frontier[-1][1] if frontier else 0


def solve_case(items, W):
    """items: usable (weight <= W), value > 0. Returns optimal value."""
    n = len(items)
    if n == 0 or W == 0:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    cost_w = n * W if n * W <= 2_000_000 else None
    cost_v = n * total_v if n * total_v <= 2_000_000 else None
    if n <= 30:
        mitm_cost = 1 << (n // 2 + 1)
        dp_cost = min(c for c in (cost_w, cost_v) if c is not None) \
            if (cost_w is not None or cost_v is not None) else None
        if dp_cost is None or mitm_cost <= dp_cost:
            return meet_in_middle(items, W)
    if cost_w is not None:
        return dp_weight(items, W)
    if cost_v is not None:
        return dp_value(items, W, total_v)
    if n <= 30:
        return meet_in_middle(items, W)
    return pareto(items, W)


def main():
    in_dir = "/input"
    out_dir = "/output"
    names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
    in_name = names[0]
    with open(os.path.join(in_dir, in_name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    pos = 0
    t = nums[pos]
    pos += 1
    answers = []
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            w = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if w <= W and v > 0:
                items.append((w, v))
        answers.append(str(solve_case(items, W)))
    os.makedirs(out_dir, exist_ok=True)
    out_name = in_name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(answers))
        if answers:
            fh.write("\n")


if __name__ == "__main__":
    main()
