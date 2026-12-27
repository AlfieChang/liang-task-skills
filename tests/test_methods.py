"""Public, synthetic acceptance examples. No host, accounts or network."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "skills/liang-before-task"
SCRIPT = BEFORE / "scripts/scenario_risk.py"
SAMPLE = BEFORE / "references/scenario.json"


def load_model():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


class Methods(unittest.TestCase):
    def test_standalone_guide_links(self):
        entry = (BEFORE / "SKILL.md").read_text(encoding="utf-8")
        for page in ("prompt", "techniques"):
            rel = f"references/{page}.md"
            self.assertIn(f"]({rel})", entry)
            self.assertTrue((BEFORE / rel).is_file())
        prompt = (BEFORE / "references/prompt.md").read_text(encoding="utf-8")
        for title in ("任务", "可用工具", "约束", "交付"):
            self.assertIn(f"【{title}】", prompt)
        for folder in ("liang-before-task", "liang-after-task"):
            self.assertIn('version: "1.2.0"', (ROOT / "skills" / folder / "SKILL.md").read_text(encoding="utf-8"))

    def test_reproducible_against_enumeration(self):
        from scenario_risk import simulate
        model = load_model()
        first = simulate(model, runs=20000, seed=31)
        self.assertEqual(first, simulate(model, runs=20000, seed=31))
        self.assertEqual(first["basis"], "hypothetical")
        # Total minutes 15, 20, 25, 30 have weights 6, 2, 3, 1 respectively.
        self.assertAlmostEqual(first["share_above"], 4 / 12, delta=.02)
        self.assertIn(first["p50"], (15, 20))  # median lies on a mass boundary
        self.assertEqual(first["p90"], 25)
        self.assertEqual(first["above_limit"] + first["at_or_below"], 20000)

    def test_dependency_can_change_risk(self):
        from scenario_risk import simulate
        model = load_model()
        # Same marginals as the example. All slow transfers now pair with slow processing.
        model["groups"] = [{"name": "joint", "source": "synthetic",
                            "cases": [[10, 8], [20, 1], [25, 3]]}]
        model["limit"] = 25
        result = simulate(model)
        self.assertAlmostEqual(result["share_above"], .25, delta=.02)
        self.assertEqual(result["p90"], 30)

    def test_exact_limit_and_all_above(self):
        from scenario_risk import simulate
        model = load_model()
        model["groups"] = [{"name": "single", "source": "test", "cases": [[15, 1]]}]
        self.assertEqual(simulate(model, runs=100)["above_limit"], 0)
        model["limit"] -= 1
        self.assertEqual(simulate(model, runs=100)["above_limit"], 100)

    def test_bad_input_fails_closed(self):
        from scenario_risk import simulate
        for key, bad in [("groups", []), ("base", True), ("limit", -1),
                         ("basis", "prediction"), ("dependence", ""), ("unexpected", 1)]:
            with self.assertRaises(ValueError):
                simulate({**load_model(), key: bad})
        for bad in [[[1, 0]], [[1, -2]], [[1]], [[None, 2]], [[3, True]], [[1.1, 1]]]:
            model = load_model()
            model["groups"][0]["cases"] = bad
            with self.assertRaises(ValueError):
                simulate(model)
        model = load_model()
        model["groups"] *= 2
        with self.assertRaises(ValueError):
            simulate(model)
        for n in (1, True, 100001):
            with self.assertRaises(ValueError):
                simulate(load_model(), runs=n)

    def test_cli_uses_read_only_input(self):
        original = SAMPLE.read_bytes()
        p = subprocess.run([sys.executable, "-I", "-B", SCRIPT, SAMPLE, "--runs", "2000"],
                           capture_output=True, check=True)
        self.assertEqual(json.loads(p.stdout)["runs"], 2000)
        self.assertEqual(SAMPLE.read_bytes(), original)
        for path in (SCRIPT, BEFORE, BEFORE / "missing-input.json"):
            bad = subprocess.run([sys.executable, "-I", "-B", SCRIPT, path], capture_output=True)
            self.assertEqual(bad.returncode, 2)
            self.assertFalse(bad.stdout)
            self.assertNotIn(b"Traceback", bad.stderr)

    def test_repeated_fields(self):
        from scenario_risk import parse_model
        with self.assertRaises(ValueError):
            parse_model('{"base":0,"base":1}')


sys.path.insert(0, str(BEFORE / "scripts"))
if __name__ == "__main__":
    unittest.main()
