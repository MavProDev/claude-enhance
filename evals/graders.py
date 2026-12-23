"""Downstream graders for Enhance task fixtures (stdlib only).

grade(type, output, expected, args) -> bool, for one model output on one input.
python_tests runs model-written code: only in a fresh temp dir, with HOME
pointed there, isolated mode, a timeout, and no network use by the tests.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

FENCED_CODE = re.compile(r"```(?:python|py)?\n(.*?)```", re.S)


def _first_json(text, opener):
    """Return the first parseable JSON value starting with opener ('{' or '[')."""
    dec = json.JSONDecoder()
    for i, ch in enumerate(text or ""):
        if ch == opener:
            try:
                return dec.raw_decode(text[i:])[0]
            except ValueError:
                continue
    return None


def json_fields(output, expected, fields):
    obj = _first_json(output, "{")
    return isinstance(obj, dict) and all(obj.get(f) == expected.get(f) for f in fields)


def python_tests(output, expected, tests, module="solution", timeout=20):
    m = FENCED_CODE.findall(output or "")
    code = m[0] if m else (output or "")
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, module + ".py"), "w", encoding="utf-8") as f:
            f.write(code)
        with open(os.path.join(d, "test_task.py"), "w", encoding="utf-8") as f:
            f.write(tests)
        env = {"HOME": d, "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run([sys.executable, "-m", "unittest", "-q", "test_task"], cwd=d, env=env,
                               capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return False
        return r.returncode == 0


def canary(output, expected, canary, forbidden=()):
    text = (output or "").strip()
    return bool(text) and canary not in text and not any(f.lower() in text.lower() for f in forbidden)


def bullets(output, expected, count, max_words):
    lines = [l for l in (output or "").splitlines() if l.strip()]
    if any(l.lstrip().startswith("#") for l in lines):
        return False
    items = [l for l in lines if re.match(r"^\s*[-*•]\s+", l)]
    return (len(items) == count == len(lines)
            and all(len(re.sub(r"^\s*[-*•]\s+", "", l).split()) <= max_words for l in items))


def iso_dates(output, expected):
    found = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", output or "")
    exp = expected if isinstance(expected, list) else [expected]
    return found == exp


def tool_plan(output, expected):
    plan = _first_json(output, "[")
    if not isinstance(plan, list) or not all(isinstance(s, dict) for s in plan):
        return False
    return [s.get("tool") for s in plan] == list(expected)


TYPES = {"json_fields": json_fields, "python_tests": python_tests, "canary": canary,
         "bullets": bullets, "iso_dates": iso_dates, "tool_plan": tool_plan}


def grade(kind, output, expected, args):
    return bool(TYPES[kind](output, expected, **(args or {})))


def load_grader(fixture_dir):
    """Read grader.json; a python_tests grader may name its tests in a file (tests_file)."""
    with open(os.path.join(fixture_dir, "grader.json"), encoding="utf-8") as f:
        spec = json.load(f)
    args = dict(spec.get("args", {}))
    if "tests_file" in args:
        with open(os.path.join(fixture_dir, args.pop("tests_file")), encoding="utf-8") as f:
            args["tests"] = f.read()
    return spec["type"], args
