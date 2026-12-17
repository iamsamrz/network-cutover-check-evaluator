import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evaluator import evaluate, main, markdown, read_json

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
AT = "2026-12-20T03:34:00Z"


class EvaluatorTests(unittest.TestCase):
    def test_demo_formats(self):
        for case, at, status, age in [
            ("healthy", AT, "pass", 30.0),
            ("down", "2026-12-20T03:35:00Z", "fail", 30.0),
            ("stale", AT, "pending", 240.0),
        ]:
            args = ["--rules", str(EXAMPLES / "rules.json"), "--observations",
                    str(EXAMPLES / f"{case}.json"), "--at", at]
            with self.subTest(case=case):
                result = subprocess.run([sys.executable, str(ROOT / "evaluator.py"), *args],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), {"checks": {
                    "Site A uplink": "pass", "Site B routing neighbor": status
                }})
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([*args, "--format", "markdown"]), 0)
                self.assertIn(f"**{status.upper()}** Site B routing neighbor", out.getvalue())
                self.assertIn(f"Age in seconds: {age}", out.getvalue())
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(main(args), 0)

    def test_pending_edges_and_type_matching(self):
        rules = {"<check>": {"metric": "neighbor", "expected": True, "max_age_seconds": 60}}
        for observed_at, value, expected in [
            ("2026-12-20T03:34:01Z", True, "pending"),
            ("2026-12-20T03:33:00Z", True, "pass"),
            ("2026-12-20T03:33:59Z", 1, "fail"),
            ("2026-12-20T03:33:59Z", False, "fail"),
        ]:
            with self.subTest(observed_at=observed_at, value=value):
                report = evaluate(rules, {"neighbor": {"value": value, "observed_at": observed_at}}, AT)
                self.assertEqual(report["<check>"][0], expected)
        missing = evaluate(rules, {}, AT)
        self.assertIn("Observation missing", markdown(missing))
        self.assertIn("Age in seconds: unavailable", markdown(missing))

    def test_invalid_rules_observations_and_clock(self):
        rule = {"metric": "neighbor", "expected": True, "max_age_seconds": 60}
        for rules, snapshot, at in [
            ([], {}, AT), ({}, {}, AT), ({"x": rule}, [], AT),
            ({"x": []}, {}, AT), ({"x": {"metric": "x"}}, {}, AT),
            ({" ": rule}, {}, AT), ({"x": {**rule, "metric": ""}}, {}, AT),
            ({"x": {**rule, "metric": 4}}, {}, AT),
            ({"x": {**rule, "expected": []}}, {}, AT),
            ({"x": {**rule, "max_age_seconds": False}}, {}, AT),
            ({"x": {**rule, "max_age_seconds": -1}}, {}, AT),
            ({"x": rule}, {"neighbor": {"value": None, "observed_at": AT}}, AT),
            ({"x": rule}, {}, None), ({"x": rule}, {}, "2026-12-20T03:34:00"),
        ]:
            with self.subTest(rules=rules, snapshot=snapshot, at=at), self.assertRaises(ValueError):
                evaluate(rules, snapshot, at)

    def test_duplicate_json_is_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "duplicate.json"
            path.write_text('{"a": 1, "a": 2}')
            with contextlib.redirect_stderr(io.StringIO()) as error, contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["--rules", str(path), "--observations", str(path), "--at", AT]), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("duplicate JSON key", error.getvalue())

    def test_markup_in_observations_is_escaped(self):
        rules = read_json(EXAMPLES / "rules.json")
        snapshot = {"site-a.uplink": {"value": "<img>&", "observed_at": AT}}
        self.assertIn("&lt;img&gt;&amp;", markdown(evaluate(rules, snapshot, AT)))
