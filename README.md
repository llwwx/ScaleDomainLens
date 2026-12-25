# ScaleDomainLens

**Catch invisible points and invalid scale domains before plotting.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Check each supplied series' x/y point and optional uncertainty bounds against linear or log axis domains, report nonpositive values, invalid bounds and explicit viewport clipping. Compute surviving point counts; never silently drop a point.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
scaledomainlens examples/clean.json
scaledomainlens examples/flagged.json --json
```

Or run without installing: `python scaledomainlens.py examples/clean.json`.

## Input contract

axis map x/y {scale:linear/log, optional limits:[lo,hi]}; series [{id,points:[{x,y, optional x_low/x_high/y_low/y_high}]}]. Error bounds must both exist and contain the point. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from scaledomainlens import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
series: 1
points: 2
visible: 2
violations: 0
exit: 0
```
### Flagged fixture

```text
series: 1
points: 2
visible: 0
violations: 3
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Numerical preflight only; does not render or read figure files. Linear axes permit negative values; log axes require positive points and error bounds.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
