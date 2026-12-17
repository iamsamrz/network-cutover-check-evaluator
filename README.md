# Network Cutover Check Evaluator

[![Tests](https://github.com/iamsamrz/network-cutover-check-evaluator/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/iamsamrz/network-cutover-check-evaluator/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/iamsamrz/network-cutover-check-evaluator)](https://github.com/iamsamrz/network-cutover-check-evaluator/releases/latest)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](#quick-start)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fiamsamrz%2Fnetwork-cutover-check-evaluator%2Fcoverage-badge%2Fcoverage-badge.json)](https://github.com/iamsamrz/network-cutover-check-evaluator/actions/workflows/tests.yml)

Turn timestamped network observations into `pass`, `fail`, or `pending` checks for a cutover. The evaluator runs offline with the Python standard library.

## Quick start

Use Python 3.9 or later from the repository root.

```sh
python3 evaluator.py --rules examples/rules.json --observations examples/stale.json \
  --at 2026-12-19T22:34:00-05:00 > checks.json
python3 evaluator.py --rules examples/rules.json --observations examples/stale.json \
  --at 2026-12-19T22:34:00-05:00 --format markdown > checks.md
```

`checks.json` can go directly into [Network Cutover Go/No-Go](https://github.com/iamsamrz/network-cutover-go-no-go). Markdown lists each check’s expected value, observed value, age in seconds, and reason.

## Rules and observations

- Rules map check names to `metric`, `expected`, and a nonnegative integer `max_age_seconds`.
- Observations map metric names to `value` and `observed_at`. Observation and evaluation timestamps require a UTC offset. Strings, booleans, and integers compare by value and type.
- A fresh matching observation passes. A fresh mismatch fails. Missing, stale, or future-dated observations are pending. An observation exactly at its maximum age is fresh.
- Exit 0 means evaluation completed and the statuses were written. Invalid input exits 2 with an error on stderr. Go/No-Go turns the resulting statuses into a cutover decision.

## End-to-end two-site demo

| Observation | Local evaluation time | Site B check | Go/No-Go | Evidence Verifier |
| --- | --- | --- | --- | --- |
| Healthy | 10:34 p.m. | Pass | PROCEED | Verified |
| Down | 10:35 p.m. | Fail | ROLL BACK | Verified |
| Stale | 10:34 p.m. | Pending | HOLD | Verified |

CI replays each case with pinned v1.0.0 commits of Go/No-Go and [Network Cutover Evidence Verifier](https://github.com/iamsamrz/network-cutover-evidence-verifier). The verifier checks the decision replay and the hash of the generated checks. See the [contribution guide](CONTRIBUTING.md) to run the same replay locally and the [changelog](CHANGELOG.md) for release details.
