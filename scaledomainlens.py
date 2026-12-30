"""Catch invisible points and invalid scale domains before plotting."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "ScaleDomainLens"
TAGLINE = "Catch invisible points and invalid scale domains before plotting."


def _advice(axes, extrema, issues):
    """Only propose valid bounds, preserving every part of an existing viewport."""
    result = {}
    for name, axis in axes.items():
        lo, hi = extrema[name]
        limits = axis.get("limits")
        blockers = sorted(
            {
                row["reason"]
                for row in issues
                if row["axis"] == name and row["reason"] != "viewport_clipping"
            }
        )
        if limits:
            lo, hi = min(lo, limits[0]), max(hi, limits[1])
        if lo == hi and not blockers:
            blockers.append("constant_domain")
        result[name] = {
            "extent": extrema[name],
            "suggested_limits": None if blockers else [lo, hi],
            "blockers": blockers,
        }
    return result


def analyze(data, base_dir):
    suggest = data.get("suggest_limits", False)
    if not isinstance(suggest, bool):
        raise ValueError("suggest_limits must be boolean")
    extrema = {"x": [math.inf, -math.inf], "y": [math.inf, -math.inf]}
    axes = data["axes"]
    if not isinstance(axes, dict) or axes.keys() != {"x", "y"}:
        raise ValueError("need axes")
    for a in axes.values():
        if not isinstance(a, dict) or a["scale"] not in ("linear", "log"):
            raise ValueError("unsupported scale")
        if "limits" in a:
            lim = a["limits"]
            if (
                not isinstance(lim, list)
                or len(lim) != 2
                or num(lim[0]) >= num(lim[1])
                or (a["scale"] == "log" and lim[0] <= 0)
            ):
                raise ValueError("invalid limits")
    seen = set()
    issues = []
    out = []
    count = 0
    for r in rows(data, "series"):
        k = r["id"]
        pts = rows(r, "points")
        if not isinstance(k, str) or not k or k in seen or not pts:
            raise ValueError("invalid series")
        seen.add(k)
        good = 0
        for i, pt in enumerate(pts):
            fail = False
            count += 1
            for axis in ("x", "y"):
                val = num(pt[axis])
                low = axis + "_low"
                high = axis + "_high"
                a = axes[axis]
                if (low in pt) != (high in pt):
                    raise ValueError("incomplete uncertainty interval")
                vals = [val]
                if low in pt:
                    lower = num(pt[low])
                    h = num(pt[high])
                    if not lower <= val <= h:
                        issues.append(
                            {"series": k, "index": i, "axis": axis, "reason": "invalid_interval"}
                        )
                        fail = True
                    vals.extend([lower, h])
                if suggest:
                    extent = extrema[axis]
                    extent[0] = min(extent[0], *vals)
                    extent[1] = max(extent[1], *vals)
                if a["scale"] == "log" and min(vals) <= 0:
                    issues.append(
                        {"series": k, "index": i, "axis": axis, "reason": "nonpositive_log"}
                    )
                    fail = True
                if "limits" in a and (min(vals) < a["limits"][0] or max(vals) > a["limits"][1]):
                    issues.append(
                        {"series": k, "index": i, "axis": axis, "reason": "viewport_clipping"}
                    )
                    fail = True
            good += not fail
        out.append({"id": k, "points": len(pts), "fully_visible": good})
    if not out:
        raise ValueError("need series")
    result = report(
        not issues,
        {
            "series": len(out),
            "points": count,
            "visible": sum(x["fully_visible"] for x in out),
            "violations": len(issues),
        },
        {"series": out, "violations": issues},
    )
    if suggest:
        advice = _advice(axes, extrema, issues)
        result["details"]["axis_advice"] = advice
        result["summary"]["blocked_axes"] = sum(bool(row["blockers"]) for row in advice.values())
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
