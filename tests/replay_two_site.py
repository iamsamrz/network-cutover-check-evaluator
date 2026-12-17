"""Run the evaluator, released decision engine, and released evidence verifier."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def run(script, args, expected_exit):
    result = subprocess.run([sys.executable, str(script), *map(str, args)],
                            capture_output=True, text=True, check=False)
    if result.returncode != expected_exit:
        raise ValueError(f"{script.name} exited {result.returncode}, expected {expected_exit}: {result.stderr}")
    return json.loads(result.stdout)


def replay(engine, verifier, directory):
    sources = engine.parent / "examples"
    plan = directory / "planner-report.json"
    rollback = directory / "rollback-report.json"
    shutil.copyfile(sources / plan.name, plan)
    shutil.copyfile(sources / rollback.name, rollback)
    checks = directory / "checks.json"
    recorded = directory / "recorded.json"
    for name, time, check_status, expected, code in [
        ("healthy", "22:34:00", "pass", "proceed", 0),
        ("down", "22:35:00", "fail", "roll_back", 3),
        ("stale", "22:34:00", "pending", "hold", 1),
    ]:
        at = f"2026-12-19T{time}-05:00"
        report = run(ROOT / "evaluator.py", [
            "--rules", ROOT / "examples/rules.json",
            "--observations", ROOT / "examples" / f"{name}.json", "--at", at,
        ], 0)
        assert report["checks"] == {"Site A uplink": "pass", "Site B routing neighbor": check_status}
        checks.write_text(json.dumps(report), encoding="utf-8")
        decision = run(engine, ["--plan", plan, "--rollback", rollback,
                                "--checks", checks, "--at", at], code)
        assert decision["decision"] == expected
        recorded.write_text(json.dumps(decision), encoding="utf-8")
        manifest = run(verifier, ["--engine", engine, "--evidence", directory,
                                  "--recorded", recorded], 0)
        assert manifest["status"] == "verified" and manifest["differences"] == []
        assert manifest["recorded_decision"] == manifest["replayed_decision"] == expected
        assert manifest["files"]["checks"]["sha256"] == hashlib.sha256(checks.read_bytes()).hexdigest()
        print(f"{name}: {check_status} -> {expected.upper()} (exit {code}) -> verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--verifier", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        replay(args.engine.resolve(), args.verifier.resolve(), Path(temp))
