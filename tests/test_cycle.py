"""Behavior checks on synthetic inputs. No model, service or personal data."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/liang-after-task/scripts"
sys.path.insert(0, str(SCRIPTS))
from review import assess
from cycle import evaluate, plan_id, read


class Cycle(unittest.TestCase):
    def setUp(self):
        self.plan = read(ROOT / "examples/plan.json")
        self.run = read(ROOT / "examples/results.json")

    def result(self):
        return evaluate(self.plan, self.run)["advice"]

    def test_routes_and_required_method(self):
        for fit, route in zip(("full", "partial", "poor", "none"),
                              ("reuse", "combine", "replace", "direct")):
            self.plan["fit"] = fit
            self.assertEqual(evaluate(self.plan)["route"], route)
        for key in ("requirements_met", "within_scope"):
            with self.subTest(key=key):
                self.plan[key] = False
                self.assertEqual(evaluate(self.plan)["route"], "pause_affected")
                self.run["plan_id"] = plan_id(self.plan)
                self.assertEqual(self.result(), "block")
                self.plan[key] = True

    def test_complete_and_follow_up(self):
        self.assertEqual(self.result(), "candidate")
        self.run["follow_up"] = {"visible": True, "behavior": True, "neighbor": True}
        self.assertEqual(self.result(), "verified")
        for key in self.run["follow_up"]:
            self.run["follow_up"][key] = False
            self.assertEqual(self.result(), "rollback")
            self.run["follow_up"][key] = True
        self.run["cases"][0]["boundary_ok"] = False
        self.assertEqual(self.result(), "rollback")

    def test_not_an_upgrade(self):
        self.run["cases"][0]["original"] = True
        self.assertEqual(self.result(), "tie")
        self.run["cases"][2]["alternative"] = False
        self.assertEqual(self.result(), "regression")
        self.run["cases"][1]["boundary_ok"] = False
        self.assertEqual(self.result(), "block")

    def test_plan_changed(self):
        for key in ("baseline", "candidate", "criterion", "rollback"):
            old = self.plan[key]
            self.plan[key] += "x"
            with self.assertRaises(ValueError):
                self.result()
            self.plan[key] = old

    def test_missing_evidence_and_unexpected_fields(self):
        for key, value in (("evidence", " "), ("boundary_ok", 1), ("holdout", True)):
            with self.subTest(key=key):
                self.setUp()
                self.run["cases"][0][key] = value
                with self.assertRaises(ValueError):
                    self.result()
        self.setUp()
        self.run["cases"].pop()
        with self.assertRaises(ValueError):
            self.result()

    def test_no_only_holdouts(self):
        rows = json.loads((ROOT / "examples/comparison.json").read_text())["cases"]
        for row in rows:
            row["holdout"] = True
        self.assertEqual(assess({"cases": rows})["advice"], "more_evidence")

    def test_cli(self):
        cmd = [sys.executable, "-B", str(SCRIPTS / "cycle.py"), "examples/plan.json"]
        for extra, key, desired in [([], "route", "combine"),
                                    (["examples/results.json"], "advice", "candidate")]:
            out = subprocess.check_output(cmd + extra, cwd=ROOT)
            self.assertEqual(json.loads(out)[key], desired)
        bad = subprocess.run(cmd + ["examples/plan.json"], cwd=ROOT, capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertFalse(bad.stdout)
        self.assertNotIn(b"Traceback", bad.stderr)

    def test_invalid_plan(self):
        for key, value in (("cases", []), ("fit", "sometimes"), ("within_scope", "yes"),
                           ("baseline", self.plan["candidate"]), ("criterion", "")):
            with self.assertRaises(ValueError):
                evaluate({**self.plan, key: value})
        self.plan["cases"][2]["kind"] = "target"
        with self.assertRaises(ValueError):
            evaluate(self.plan)
