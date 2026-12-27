"""Offline sampling of nonnegative, additive durations or costs in whole units."""
import argparse
from bisect import bisect_right
from itertools import accumulate
import json
from pathlib import Path
import random


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, expected):
    check(type(obj) is dict and set(obj) == set(expected.split()),
          "expected fields: " + expected)


def unique(pairs):
    check(len(dict(pairs)) == len(pairs), "duplicate JSON field")
    return dict(pairs)


def parse_model(raw):
    return json.loads(raw, object_pairs_hook=unique)


def label(value):
    check(isinstance(value, str) and value.strip(), "missing label, source or assumption")
    return value.strip()


def amount(value):
    check(type(value) is int and 0 <= value <= 10**12,
          "use whole nonnegative units up to 10^12")
    return value


def prepare(groups):
    check(type(groups) is list and 1 <= len(groups) <= 32, "expected 1 to 32 groups")
    seen = set()
    blocks = []
    for group in groups:
        fields(group, "name source cases")
        name = label(group["name"])
        check(name not in seen, "duplicate group name")
        seen.add(name)
        label(group["source"])
        cases = group["cases"]
        check(type(cases) is list and 1 <= len(cases) <= 10000, "invalid case count")
        values, weights = [], []
        for pair in cases:
            check(type(pair) is list and len(pair) == 2, "expected [amount, weight]")
            values.append(amount(pair[0]))
            check(amount(pair[1]) > 0, "weights must be positive")
            weights.append(pair[1])
        blocks.append((values, list(accumulate(weights))))
    return blocks


def simulate(model, runs=20000, seed=31):
    """Draw one outcome per independent group. Never infer a distribution."""
    fields(model, "unit base limit basis dependence groups")
    unit = label(model["unit"])
    label(model["dependence"])
    check(model["basis"] in ("observed", "hypothetical", "mixed"), "invalid basis")
    check(type(runs) is int and 100 <= runs <= 100000, "runs must be 100..100000")
    check(type(seed) is int, "integer seed required")
    fixed, limit = amount(model["base"]), amount(model["limit"])
    blocks = prepare(model["groups"])
    rng = random.Random(seed)
    totals = []
    for _ in range(runs):
        total = fixed
        for values, cumulative in blocks:
            ticket = rng.randrange(cumulative[-1])
            total += values[bisect_right(cumulative, ticket)]
        totals.append(total)

    totals.sort()
    within = bisect_right(totals, limit)
    return {
        "basis": model["basis"], "unit": unit, "limit": limit,
        "runs": runs, "seed": seed, "groups": len(blocks),
        "at_or_below": within, "above_limit": runs - within,
        "share_above": (runs - within) / runs,
        "mean": sum(totals) / runs,
        "p50": totals[(runs - 1) // 2],
        "p90": totals[(9 * runs - 1) // 10],
        "note": "Conditional on the supplied model. A zero count cannot rule out risk.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--runs", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=31)
    args = parser.parse_args()
    try:
        check(args.model.is_file(), "expected a local JSON file")
        with args.model.open("rb") as stream:
            raw = stream.read(2_000_001)
        check(len(raw) <= 2_000_000, "input exceeds 2 MB")
        result = simulate(parse_model(raw.decode("utf-8-sig")), args.runs, args.seed)
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
