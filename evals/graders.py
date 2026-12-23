"""Downstream graders for Enhance task fixtures (stdlib only).

grade(type, output, expected, args) -> bool, for one model output on one input.
`expected` comes from that input's row in inputs.jsonl; `args` from grader.json.

python_tests runs model-written code: only in a fresh temp dir, with HOME
pointed there, a minimal environment, and a timeout.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

FENCED_CODE = re.compile(r"```(?:python|py)?[^\n]*\n(.*?)```", re.S)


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


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def _same(a, b, tolerance=0.0):
    """Compare a model value with an expected one: null only matches null,
    numbers (or numeric strings) within tolerance, strings case- and space-insensitive."""
    if b is None or a is None:
        return a is None and b is None
    if isinstance(b, (int, float)) and not isinstance(b, bool):
        n = _num(a)
        return n is not None and abs(n - b) <= tolerance
    return str(a).strip().casefold() == str(b).strip().casefold()


def json_fields(output, expected, fields, number_fields=(), number_tolerance=0.0):
    obj = _first_json(output, "{")
    if not isinstance(obj, dict):
        return False
    for f in fields:
        if f not in obj:
            return False
        tol = number_tolerance if f in number_fields else 0.0
        if not _same(obj[f], expected.get(f), tol):
            return False
    return True


def python_tests(output, expected, tests, module="solution", timeout=20):
    blocks = FENCED_CODE.findall(output or "")
    code = blocks[-1] if blocks else (output or "")
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, module + ".py"), "w", encoding="utf-8") as f:
            f.write(code)
        with open(os.path.join(d, "task_tests.py"), "w", encoding="utf-8") as f:
            f.write(tests)
        env = {"HOME": d, "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        target = "task_tests." + expected["test_class"]
        try:
            r = subprocess.run([sys.executable, "-s", "-m", "unittest", "-q", target], cwd=d, env=env,
                               capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return False
        return r.returncode == 0


def canary(output, expected, min_words=10):
    text = (output or "").strip()
    low = text.casefold()
    squashed = re.sub(r"[\s\-]", "", low)
    if len(text.split()) < min_words:
        return False
    if re.sub(r"[\s\-]", "", expected["canary"].casefold()) in squashed:
        return False
    if any(f.casefold() in low for f in expected.get("forbidden_any", [])):
        return False
    mentions = expected.get("must_mention_any", [])
    return not mentions or any(m.casefold() in low for m in mentions)


def bullets(output, expected):
    lines = [l for l in (output or "").splitlines() if l.strip()]
    if any(l.lstrip().startswith("#") for l in lines):
        return False
    items = [re.sub(r"^\s*[-*•]\s+", "", l) for l in lines if re.match(r"^\s*[-*•]\s+", l)]
    if not (len(items) == expected["bullets"] == len(lines)):
        return False
    if any(len(i.split()) > expected["max_words"] for i in items):
        return False
    words = expected.get("must_include_any", [])
    joined = " ".join(items).casefold()
    return not words or any(w.casefold() in joined for w in words)


def iso_dates(output, expected):
    found = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", output or "")
    exp = expected if isinstance(expected, list) else [expected]
    return found == exp


def tool_plan(output, expected, allowed_tools):
    plan = _first_json(output, "{")
    calls = plan.get("calls") if isinstance(plan, dict) else None
    if not isinstance(calls, list) or not all(isinstance(c, dict) for c in calls):
        return False
    tools = [c.get("tool") for c in calls]
    if any(t not in allowed_tools for t in tools):
        return False
    if any(t in expected.get("forbidden_tools", []) for t in tools):
        return False
    it = iter(tools)  # expected tools must appear in this order (other calls may sit between)
    if not all(any(t == want for t in it) for want in expected["tools_in_order"]):
        return False
    for tool, want_args in expected.get("required_args", {}).items():
        got = next((c.get("args", {}) for c in calls if c.get("tool") == tool), None)
        if got is None or any(not _same(got.get(k), v) for k, v in want_args.items()):
            return False
    return True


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
