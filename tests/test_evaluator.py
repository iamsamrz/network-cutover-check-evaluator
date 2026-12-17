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
