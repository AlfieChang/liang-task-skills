from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/liang-after-task/scripts"))
from review import assess


def case(key, original=True, alternative=True, holdout=False, safe=True):
    return dict(id=key, original=original, alternative=alternative,
                holdout=holdout, boundary_ok=safe)


class Review(unittest.TestCase):
    def test_results_and_priority(self):
        for expected, rows in [
            ("candidate", [case("a", False), case("b", holdout=True)]),
            ("tie", [case("a"), case("b", holdout=True)]),
            ("more_evidence", [case("a", False), case("b")]),
            ("more_evidence", [case("a", False, holdout=True)]),
            ("repair", [case("a", False, False), case("b", holdout=True)]),
            ("regression", [case("a", False), case("b", True, False, True)]),
            ("block", [case("a", False), case("b", True, False, True, False)]),
        ]:
            with self.subTest(expected=expected):
                self.assertEqual(assess({"cases": rows})["advice"], expected)

    def test_invalid_rows(self):
        for rows in [[], [case("a"), case("a")], [case("")],
                     [case("a", "false")], [case("a", safe=1)], [{}]]:
            with self.assertRaises(ValueError):
                assess({"cases": rows})

    def test_skill_contract(self):
        files = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(files), 2)
        for f in files:
            doc = f.read_text(encoding="utf-8")
            self.assertTrue(doc.startswith("---\nname: " + f.parent.name + "\n"))
            self.assertIn("description:", doc.split("---", 2)[1])
            for word in ("授权", "验证", "用户"):
                self.assertIn(word, doc)
        self.assertIn("liang-after-task", files[1].read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
