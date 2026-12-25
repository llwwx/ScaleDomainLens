<div align="center">

<img src="assets/banner.svg" alt="ScaleDomainLens · Catch invisible points and invalid scale domains before plotting." width="100%">

**Catch invisible points and invalid scale domains before plotting.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/ScaleDomainLens/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## Why ScaleDomainLens?

- A log axis receives zero.
- An error bar crosses the domain.
- An axis limit clips an observation.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · violations" width="100%">

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python scaledomainlens.py examples/clean.json
python -m pip install .
scaledomainlens examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
scaledomainlens examples/flagged.json
```

<img src="assets/demo.svg" alt="ScaleDomainLens terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Check each supplied series' x/y point and optional uncertainty bounds against linear or log axis domains, report nonpositive values, invalid bounds and explicit viewport clipping. Compute surviving point counts; never silently drop a point.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from scaledomainlens import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["series"][0]["points"][1]["y"] = 0
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "series": 1,
  "points": 2,
  "visible": 1,
  "violations": 2
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
scaledomainlens examples/clean.json --json > report.json
```

## Input and output

axis map x/y {scale:linear/log, optional limits:[lo,hi]}; series [{id,points:[{x,y, optional x_low/x_high/y_low/y_high}]}]. Error bounds must both exist and contain the point.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `axes` | object (2) | object (2) |
| `series` | array (1) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `series` | `1` | `1` |
| `points` | `2` | `2` |
| `visible` | `2` | `0` |
| `violations` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
scaledomainlens [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Numerical preflight only; does not render or read figure files. Linear axes permit negative values; log axes require positive points and error bounds.

## Development

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
