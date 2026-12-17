# Contributing

Use fictional observations and run the evaluator tests before opening a PR.

```sh
python3 -m unittest discover -s tests -v
python3 -m pip install 'coverage==7.15.4'
python3 -m coverage erase
python3 -m coverage run -m unittest discover -s tests
python3 -m coverage combine
python3 -m coverage report --fail-under=95
```

With both downstream v1.0.0 repositories checked out as siblings, replay the demo.

```sh
python3 tests/replay_two_site.py \
  --engine ../network-cutover-go-no-go/cutover.py \
  --verifier ../network-cutover-evidence-verifier/verifier.py
```

CI runs Python 3.9 and 3.14 and requires at least 95% combined line and branch coverage. Record user-facing changes under [Unreleased](CHANGELOG.md#unreleased).
