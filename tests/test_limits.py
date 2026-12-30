"""Regression cases for limits."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import scaledomainlens as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="limits"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class LimitsTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("limits.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "limits.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_error_bar_extends_existing_range(self):
        advice = check()["details"]["axis_advice"]
        self.assertEqual(advice["y"]["extent"], [0.5, 120])
        self.assertEqual(advice["y"]["suggested_limits"], [0.1, 120])
        self.assertEqual(advice["x"]["suggested_limits"], [0, 1])

    def test_invalid_axis_does_not_block_other_axis(self):
        advice = check(**load("flagged"))["details"]["axis_advice"]
        self.assertEqual(advice["y"]["blockers"], ["nonpositive_log"])
        self.assertIsNone(advice["y"]["suggested_limits"])
        self.assertEqual(advice["x"]["suggested_limits"], [0, 1])

    def test_constant_domain_and_invalid_interval(self):
        advice = check(series=[{"id": "s", "points": [{"x": 1, "y": 2, "y_low": 3, "y_high": 5}]}])[
            "details"
        ]["axis_advice"]
        self.assertEqual(advice["x"]["blockers"], ["constant_domain"])
        self.assertEqual(advice["y"]["blockers"], ["invalid_interval"])

    def test_multiple_series_and_option_type(self):
        result = check(series=load()["series"] + [{"id": "b", "points": [{"x": -2, "y": 0.01}]}])
        self.assertEqual(result["details"]["axis_advice"]["y"]["suggested_limits"], [0.01, 120])
        with self.assertRaises(ValueError):
            check(suggest_limits=1)
