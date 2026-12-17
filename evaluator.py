"""Evaluate timestamped network observations against explicit expectations."""

import argparse
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import sys


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamps must contain a UTC offset")
    parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    if parsed.utcoffset() is None:
        raise ValueError("timestamps must contain a UTC offset")
    return parsed.astimezone(timezone.utc)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def fields(record, *names):
    if not isinstance(record, dict) or record.keys() != set(names):
        raise ValueError("expected an object with fields: " + ", ".join(names))
    return [record[name] for name in names]


def evaluate(rules, snapshot, at):
    now = timestamp(at)
    if not isinstance(rules, dict) or not rules:
        raise ValueError("rules must be a nonempty object")
    if not isinstance(snapshot, dict):
        raise ValueError("observations must be an object")

    observations = {}
    for metric, record in snapshot.items():
        value, observed_at = fields(record, "value", "observed_at")
        if type(value) not in (str, bool, int):
            raise ValueError(f"{metric}: observed value must be a string, boolean, or integer")
        observations[metric] = (value, timestamp(observed_at))

    results = {}
    for name, rule in sorted(rules.items()):
        metric, expected, max_age = fields(rule, "metric", "expected", "max_age_seconds")
        if not name.strip() or not isinstance(metric, str) or not metric.strip():
            raise ValueError("check names and metric names must be nonblank strings")
        if type(expected) not in (str, bool, int):
            raise ValueError(f"{name}: expected value must be a string, boolean, or integer")
        if type(max_age) is not int or max_age < 0:
            raise ValueError(f"{name}: maximum age must be a nonnegative integer")
        if metric not in observations:
            results[name] = ("pending", "Observation missing", expected, None, None)
            continue

        value, observed_at = observations[metric]
        age = (now - observed_at).total_seconds()
        if age < 0:
            status, reason = "pending", "Observation is in the future"
        elif age > max_age:
            status, reason = "pending", "Observation is stale"
        elif type(value) is type(expected) and value == expected:
            status, reason = "pass", "Matches expectation"
        else:
            status, reason = "fail", "Differs from expectation"
        results[name] = (status, reason, expected, value, age)
    return results


def markdown_text(value):
    return "".join("\\" + char if char in "\\`*_{}[]~|" else char for char in escape(value, quote=False))


def markdown(results):
    lines = ["# Cutover check evaluation", ""]
    for name, (status, reason, expected, value, age) in results.items():
        label = markdown_text(json.dumps(name)[1:-1])
        lines.extend([
            f"- **{status.upper()}** {label}. {reason}.",
            f"  - Expected: {markdown_text(json.dumps(expected))}",
            f"  - Observed: {markdown_text(json.dumps(value))}",
            f"  - Age in seconds: {age if age is not None else 'unavailable'}",
        ])
    return "\n".join(lines)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rules", type=Path, required=True)
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--at", required=True, help="evaluation time with UTC offset")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    try:
        results = evaluate(read_json(args.rules), read_json(args.observations), args.at)
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    checks = {"checks": {name: row[0] for name, row in results.items()}}
    print(markdown(results) if args.format == "markdown" else json.dumps(checks, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
