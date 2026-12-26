"""Preview a route or review one recorded iteration. Read-only. Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path

from review import assess

ROUTES = {"full": "reuse", "partial": "combine", "poor": "replace", "none": "direct"}
KINDS = {"target", "holdout", "neighbor"}


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate field")
    return dict(pairs)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or set(obj) - set(optional) != set(required.split()):
        raise ValueError("expected fields: " + required)


def text(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("expected non-empty, trimmed text")
    return value


def flags(obj, keys):
    if any(type(obj[key]) is not bool for key in keys.split()):
        raise ValueError("expected true or false")


def indexed(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("cases must be a non-empty list")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or text(row.get("id")) in result:
            raise ValueError("expected unique case IDs")
        result[row["id"]] = row
    return result


def plan_id(plan):
    data = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def evaluate(plan, run=None):
    fields(plan, "fit requirements_met within_scope baseline candidate criterion rollback cases")
    flags(plan, "requirements_met within_scope")
    for key in ("baseline", "candidate", "criterion", "rollback"):
        text(plan[key])
    if plan["baseline"] == plan["candidate"] or text(plan["fit"]) not in ROUTES:
        raise ValueError("expected distinct versions and a known fit")
    cases = indexed(plan["cases"])
    for case in cases.values():
        fields(case, "id kind")
    if {text(case["kind"]) for case in cases.values()} != KINDS:
        raise ValueError("include target, holdout and neighbor cases")
    allowed = plan["requirements_met"] and plan["within_scope"]
    route = ROUTES[plan["fit"]] if allowed else "pause_affected"
    summary = {"route": route, "plan_id": plan_id(plan)}
    if run is None:
        return summary

    fields(run, "plan_id cases", ("follow_up",))
    rows = indexed(run["cases"])
    if run["plan_id"] != summary["plan_id"] or rows.keys() != cases.keys():
        raise ValueError("plan or case list changed")
    paired = []
    for key, row in rows.items():
        fields(row, "id original alternative boundary_ok evidence")
        text(row["evidence"])
        paired.append(dict(row, holdout=cases[key]["kind"] == "holdout"))
    outcome = assess({"cases": paired})
    if not allowed:
        outcome["advice"] = "block"
    summary.update(outcome)
    if "follow_up" in run:
        # Only for a change already applied under separate maintenance authority.
        follow = run["follow_up"]
        keys = "visible behavior neighbor"
        fields(follow, keys)
        flags(follow, keys)
        summary["comparison"] = outcome["advice"]
        if not all(follow.values()) or outcome["advice"] not in ("candidate", "tie"):
            summary["advice"] = "rollback"
        else:
            summary["advice"] = "verified"
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("results", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        plan = read(args.plan)
        if args.results:
            results = read(args.results)
            if results is None:
                raise ValueError("expected a result object")
            result = evaluate(plan, results)
        else:
            result = evaluate(plan)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result))
    return 0 if (result["route"] != "pause_affected" and
                 result.get("advice") in (None, "candidate", "tie", "verified")) else 2


if __name__ == "__main__":
    raise SystemExit(main())
