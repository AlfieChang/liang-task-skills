"""Conservative advice from paired checks. No network, subprocesses or writes."""
import argparse
import json
from pathlib import Path


def assess(record):
    """Every row covers the same input and uses one human-defined pass criterion."""
    rows = record.get("cases")
    if not isinstance(rows, list) or not rows:
        raise ValueError("cases must be a non-empty list")
    seen = set()
    wins = regressions = held = failures = 0
    hard = False
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("case must be an object")
        key = row.get("id")
        if not isinstance(key, str) or not key.strip() or key.strip() in seen:
            raise ValueError("case IDs must be unique non-empty strings")
        seen.add(key.strip())
        for field in ("original", "alternative", "holdout", "boundary_ok"):
            if type(row.get(field)) is not bool:
                raise ValueError(f"{field} must be a boolean")
        hard |= not row["boundary_ok"]
        held += row["holdout"]
        wins += int(not row["original"] and row["alternative"])
        regressions += int(row["original"] and not row["alternative"])
        failures += int(not row["alternative"])
    if hard:
        advice = "block"
    elif regressions:
        advice = "regression"
    elif failures:
        advice = "repair"
    elif not held or held == len(seen):
        advice = "more_evidence"
    elif wins:
        advice = "candidate"
    else:
        advice = "tie"
    return dict(advice=advice, cases=len(rows), wins=wins, regressions=regressions,
                unresolved=failures, holdouts=held)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        record = json.loads(args.record.read_text(encoding="utf-8-sig"))
        if not isinstance(record, dict):
            raise ValueError("expected an object")
        result = assess(record)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["advice"] in ("candidate", "tie") else 2


if __name__ == "__main__":
    raise SystemExit(main())
