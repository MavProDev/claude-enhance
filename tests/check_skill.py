#!/usr/bin/env python3
"""Structural checks for the Enhance skill repository (stdlib only).

Jobs:
  skill   SKILL.md: frontmatter limits, self-safety, volatile facts, counts, superlatives,
          and evals/claims.csv: every factual sentence is listed with its source
  models  every tracked file: no model names or IDs (owner rule)
  readme  README.md: install commands, install paths, relative links, stage list,
          and (once a METHOD.md exists) the measured-results claim

Usage: python3 -I tests/check_skill.py [--job skill|models|readme|all] [--root DIR]
Exit status is 1 when any finding is reported.

Why each rule exists is recorded in audit/03-PLAN.md section 1.
"""
import argparse
import base64
import csv
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import namedtuple

Finding = namedtuple("Finding", "rule path line msg")

# Spec limits (agentskills.io specification; platform skill best practices).
NAME_MAX = 64
DESC_MAX = 1024
DESC_SOFT = 400
BODY_MAX_LINES = 500
RESERVED_NAME_WORDS = ("anthropic", "claude")
# Frontmatter keys the Agent Skills spec allows (https://agentskills.io/specification,
# fetched 2026-12-23; the same six that Claude Code says claude.ai upload accepts,
# code.claude.com/docs/en/skills L449). Keeping SKILL.md to these lets one file
# serve local installs, claude.ai upload and repo-committed skills (enhance-D10).
# Doc conflicts: a support page lists `dependencies` and a spaced, capitalised
# name example; this check follows the spec and rejects both.
SPEC_KEYS = ("name", "description", "license", "compatibility", "metadata", "allowed-tools")

# Sources that may vouch for a volatile fact on the same line.
PRIMARY_URL = re.compile(r"https://(platform\.claude\.com|code\.claude\.com|agentskills\.io)/\S*")
ALLOW_COMMENT = re.compile(r"<!--\s*allow:\s*[^;>]+;\s*https?://\S+\s*-->")

VOLATILE = [
    (re.compile(r"\d+(?:\.\d+)?\s?(?:%|percent\b)", re.I), "statistic"),
    (re.compile(r"\$\d+\.\d{2}\b|\bUSD\b"), "price"),
    (re.compile(r"\bas of\b", re.I), "dated claim"),
    (re.compile(r"\bCVE-\d{4}-\d+"), "CVE ID"),
    (re.compile(r"\bv?\d+\.\d+\.\d+\b"), "version"),
]

# Claude Code runs or substitutes these when the skill loads, so SKILL.md must
# never contain them in live form (it may mention them escaped or described).
SELF_SAFETY = [
    (re.compile(r"(^|\s)!`"), "shell-injection form (!` at line start or after whitespace)"),
    (re.compile(r"^```!"), "shell-injection fence"),
    (re.compile(r"(?<!\\)\$(ARGUMENTS|\d)"), "unescaped argument placeholder"),
    (re.compile(r"\$\{CLAUDE_"), "CLAUDE_ variable (cannot be escaped)"),
]

SUPERLATIVES = [r"maximally", r"bulletproof(?:s|ed|ing)?", r"proven", r"empirically validated", r"research-backed"]

# The owner's rule bans model names and IDs from the repo, so the denylist is
# stored encoded: the check itself must not spell the names out.
_FAMILIES_B64 = "b3B1cyxzb25uZXQsaGFpa3UsZmFibGUsbXl0aG9z"


def model_families():
    return base64.b64decode(_FAMILIES_B64).decode("ascii").split(",")


def _model_patterns():
    fam = "|".join(model_families())
    return [
        re.compile(r"\b(" + fam + r")\b", re.I),
        re.compile(r"\bclaude-(" + fam + r"|instant|\d)", re.I),
    ]


def model_hits(text):
    """Return (line_number, match) for every model name or ID in text."""
    hits = []
    pats = _model_patterns()
    for n, line in enumerate(text.splitlines(), 1):
        for p in pats:
            m = p.search(line)
            if m:
                hits.append((n, m.group(0)))
                break
    return hits


# ---------------------------------------------------------------- frontmatter

def parse_frontmatter(text):
    """Parse the small YAML subset skills use. Returns (fields, body, body_first_line).

    Supports `key: value`, quoted values, and `>` / `|` block scalars. Returns
    (None, text, 1) when the file does not start with a `---` line.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, 1
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, text, 1
    fields, i = {}, 1
    while i < end:
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", lines[i])
        if not m:
            i += 1
            continue
        key, val = m.group(1), m.group(2).strip()
        if val in (">", "|", ">-", "|-"):
            block = []
            i += 1
            while i < end and (lines[i].startswith(" ") or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            sep = " " if val.startswith(">") else "\n"
            fields[key] = sep.join(b for b in block if b).strip()
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        fields[key] = val
        i += 1
    body = "\n".join(lines[end + 1:])
    return fields, body, end + 2


def yaml_problems(text):
    """Frontmatter lines outside the small, safe YAML subset this file uses: [(line, why)].

    If the YAML doesn't parse, Claude Code loads the skill with no fields set, and an
    unquoted ' #' silently cuts a value. The standard library has no YAML parser, so
    anything a parser could read differently from a person is refused.
    """
    lines, out, seen, block, nested = text.splitlines(), [], set(), False, False
    for n, line in enumerate(lines[1:], 2):
        if line.rstrip() == "---":
            return out
        if "\t" in line:
            out.append((n, "tab"))
        if not line.strip() or (block and line.startswith("  ")):
            continue
        inner = nested and line.startswith("  ")  # metadata holds one level of keys
        m = re.match(r"^([A-Za-z_][\w-]*):(?: (.*))?$", line[2:] if inner else line)
        if not m:
            out.append((n, "not a 'key: value' line, or block text that isn't indented"))
            continue
        key, val = m.group(1), (m.group(2) or "").strip()
        if (inner, key) in seen:
            out.append((n, "key '%s' twice" % key))
        seen.add((inner, key))
        nested = inner or (key == "metadata" and not val)
        if nested and not inner:
            block = False
            continue
        block = val in (">", "|", ">-", "|-")
        quoted = re.fullmatch(r'"[^"\\]*"|\'[^\']*\'', val)
        if not block and not quoted and (not val or val[0] in "\"'[]{}>|*&!%#`@,?-~" or ": " in val or val.endswith(":") or " #" in val):
            out.append((n, "value of '%s' needs a > block or quotes" % key))
    return out + [(1, "frontmatter is never closed")]


def name_problems(name):
    problems = []
    if not name or len(name) > NAME_MAX:
        problems.append("name must be 1-%d characters" % NAME_MAX)
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name or ""):
        problems.append("name must be lowercase letters, digits and single hyphens")
    for word in RESERVED_NAME_WORDS:
        if word in (name or ""):
            problems.append("name contains reserved word '%s'" % word)
    return problems


def _third_person(desc):
    """True when the description opens like 'Rewrites…' or 'This skill…', not 'Transform…'."""
    first = (desc.split() or [""])[0]
    return bool(re.fullmatch(r"[A-Z][a-z]+s", first)) or first in ("This", "A", "An", "The")


# ---------------------------------------------------------------- skill job

def check_skill_text(text, path="SKILL.md"):
    out = []
    fields, body, first = parse_frontmatter(text)
    if fields is None:
        return [Finding("frontmatter", path, 1, "no YAML frontmatter at line 1")]
    for n, why in yaml_problems(text):
        out.append(Finding("yaml", path, n, why))
    for key in fields:
        if key not in SPEC_KEYS:
            out.append(Finding("frontmatter-keys", path, 2, "key '%s' is not in the Agent Skills spec (breaks claude.ai upload)" % key))
    for p in name_problems(fields.get("name", "")):
        out.append(Finding("name", path, 2, p))
    if fields.get("name") != "enhance":
        out.append(Finding("name", path, 2, "name must stay 'enhance' (install path compatibility)"))
    desc = fields.get("description", "")
    if not desc:
        out.append(Finding("description", path, 3, "description is empty"))
    if len(desc) > DESC_MAX:
        out.append(Finding("description", path, 3, "description is %d chars (max %d)" % (len(desc), DESC_MAX)))
    if "<" in desc or ">" in desc:
        out.append(Finding("description", path, 3, "description contains < or > (shown escaped; spec bans XML)"))
    if desc and not _third_person(desc):
        out.append(Finding("third-person", path, 3, "description should open in third person, not '%s'" % desc.split()[0]))
    if len(desc) > DESC_SOFT:
        print("note: description is %d chars (soft target %d)" % (len(desc), DESC_SOFT), file=sys.stderr)
    for word in SUPERLATIVES:
        if not word.startswith("bulletproof") and re.search(r"\b" + word + r"\b", desc, re.I):
            out.append(Finding("superlative", path, 3, "unverifiable '%s' in description" % word))

    body_lines = body.splitlines()
    if len(body_lines) >= BODY_MAX_LINES:
        out.append(Finding("length", path, first, "body is %d lines (keep under %d)" % (len(body_lines), BODY_MAX_LINES)))

    in_weights = False
    for off, line in enumerate(body_lines):
        n = first + off
        if "<!-- weights -->" in line:
            in_weights = True
        if "<!-- /weights -->" in line:
            in_weights = False
            continue
        for pat, what in SELF_SAFETY:
            if pat.search(line):
                out.append(Finding("self-safety", path, n, what))
        if not in_weights and not PRIMARY_URL.search(line) and not ALLOW_COMMENT.search(line):
            for pat, what in VOLATILE:
                if pat.search(line):
                    out.append(Finding("volatile-fact", path, n, "%s without a source on the line: %s" % (what, line.strip()[:80])))
                    break
        for word in SUPERLATIVES:
            if re.search(r"\b" + word + r"\b", line, re.I):
                out.append(Finding("superlative", path, n, "unverifiable '%s'" % word.split("(")[0]))

    stages = len(re.findall(r"(?m)^### Stage \d+", body))
    for m in re.finditer(r"(?i)\b(\d+)[- ]stages?\b", body):
        if stages and int(m.group(1)) != stages:
            line = first + body[:m.start()].count("\n")
            out.append(Finding("count", path, line, "says %s stages, file has %d" % (m.group(1), stages)))
    return out


# Sentences that state a fact, or a number someone could take for one. Each must be
# listed in evals/claims.csv, either with a source or marked as a design choice.
FACT = re.compile(r"\d|\b(?:research|stud(?:y|ies)|shows|tests|docs say|outperforms?|reduces?|improve[sd]|often|"
                  r"most reliable|can (?:drastically|generalize|make)|cuts|normally sees|helps? Claude|"
                  r"increases|boosts?|degrades?|truncates?|recommends?|according to|evidence|benchmarks?|"
                  r"twice|in half|works best|usually|uses the \w+ to decide|pick up unintended)\b", re.I)
NOT_A_FACT = re.compile(r"^#+ .*|^\*\*\d+\. |^\d+\. |https?://\S+|\b(?:Stages?|Tier|Step) \d+|(`+)(?!`).*?(?<!`)\1(?!`)")  # headings, list numbers, URLs, references, code
NUMBER = re.compile(r"\d[\d,]*")
CLAIMS = os.path.join("evals", "claims.csv")
CLAIM_MIN = 15  # characters


def check_claims(text, rows, path="SKILL.md"):
    """rows: claims.csv as dicts (id, text, kind, source, fetched, quote)."""
    out = []
    fields, body, first = parse_frontmatter(text)
    broken = [r for r in rows if None in r or None in r.values() or len(r["text"]) < CLAIM_MIN]
    if broken:  # too few or too many columns, or a text so short it would excuse unrelated lines
        return [Finding("claims", CLAIMS, 1, "%s: wrong number of columns or too short a text" % r["id"]) for r in broken]
    ids = [r["id"] for r in rows]
    out += [Finding("claims", CLAIMS, 1, "%s: id used twice" % i) for i in sorted(set(ids)) if ids.count(i) > 1]
    for r in rows:
        if r["text"] not in body:
            out.append(Finding("claims", CLAIMS, 1, "%s: its text is not in %s" % (r["id"], path)))
        if r["kind"] == "source":
            if not (PRIMARY_URL.match(r["source"]) and r["quote"].strip() and re.fullmatch(r"\d{4}-\d\d-\d\d", r["fetched"])):
                out.append(Finding("claims", CLAIMS, 1, "%s: needs a primary source, a fetch date and a quote" % r["id"]))
            for number in sorted(set(NUMBER.findall(r["text"])) - set(NUMBER.findall(r["quote"]))):
                out.append(Finding("claims", CLAIMS, 1, "%s: %s is not in the quote" % (r["id"], number)))
        elif r["kind"] != "design":
            out.append(Finding("claims", CLAIMS, 1, "%s: kind must be source or design" % r["id"]))
    m = FACT.search(fields.get("description", "")) if fields else None
    if m:
        out.append(Finding("claims", path, 3, "'%s' in the description: state facts in the body, with a source" % m.group(0)))
    skip = False  # inside a code fence or the weights table
    for off, line in enumerate(body.splitlines()):
        if re.match(r"```+[^`]*$", line) or "<!-- weights -->" in line or "<!-- /weights -->" in line:
            skip = not skip
            continue
        rest = line
        for r in sorted(rows, key=lambda r: -len(r["text"])):
            rest = rest.replace(r["text"], "")
        m = None if skip else FACT.search(NOT_A_FACT.sub("", rest))
        if m:
            out.append(Finding("claims", path, first + off, "'%s' in a sentence that is not in claims.csv: %s" % (m.group(0), line.strip()[:80])))
    return out


# ---------------------------------------------------------------- models job

def tracked_files(root):
    res = subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True, check=True)
    # -z: without it git puts quotes and escapes around names that aren't plain ASCII
    return [os.fsdecode(p) for p in res.stdout.split(b"\0") if p]


def check_models_files(root, files):
    out = []
    for rel in files:
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                text = f.read()
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        for n, _ in model_hits(text):
            out.append(Finding("model-name", rel, n, "model name or ID (owner rule: none in repo files)"))
    return out


# ---------------------------------------------------------------- readme job

# Version 1, for the README's "go back" command. The owner chose this pin over a tag.
ROLLBACK_REF = "a32d304"
RAW_URL = re.compile(r"https://raw\.githubusercontent\.com/MavProDev/claude-enhance/([^/\s]+)/([^\s\"'\\)]+)")


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _skill_stage_names(root):
    with open(os.path.join(root, "SKILL.md"), encoding="utf-8") as f:
        text = f.read()
    return [m.group(2).split()[0].lower() for m in re.finditer(r"(?m)^### Stage (\d+): (.+)$", text)]


def check_readme(root, path="README.md"):
    out = []
    with open(os.path.join(root, path), encoding="utf-8") as f:
        text = f.read()
    lines = text.splitlines()
    for n, line in enumerate(lines, 1):
        for m in RAW_URL.finditer(line):
            if m.group(1) not in ("master", ROLLBACK_REF):
                out.append(Finding("install-url", path, n, "install URL uses branch '%s', not master" % m.group(1)))
            if not os.path.exists(os.path.join(root, m.group(2))):
                out.append(Finding("install-path", path, n, "installs '%s', which is not in the repo" % m.group(2)))
            if "curl" in line and not re.search(r"\s-[a-zA-Z]*f[a-zA-Z]*\b", line):
                out.append(Finding("install-url", path, n, "curl without -f saves error pages as the skill"))
        for m in re.finditer(r"\]\(([^)\s#]+)", line):
            target = m.group(1)
            if re.match(r"[a-z]+:", target):
                continue
            if not os.path.exists(os.path.join(root, target)):
                out.append(Finding("link", path, n, "relative link target missing: " + target))
    readme_stages = [m.group(2).strip().split()[0].lower()
                     for m in re.finditer(r"(?m)^\|\s*(\d+)\.\s*([^|]+?)\s*\|", text)]
    skill_stages = _skill_stage_names(root)
    if readme_stages != skill_stages:
        out.append(Finding("stages", path, 1, "README stages %s != SKILL.md stages %s" % (readme_stages, skill_stages)))

    out += check_measured(root, text)
    methods = glob.glob(os.path.join(root, "evals", "results", "*", "METHOD.md"))
    if methods:
        method = newest_method(methods)
        rel = os.path.relpath(method, root).replace(os.sep, "/")
        first_claim = next((l for l in lines if l.strip() and not l.startswith("#")), "")
        if rel not in first_claim:
            out.append(Finding("results-claim", path, 1, "the first line of text after the title (no badge or intro above it) must link " + rel))
        with open(method, encoding="utf-8") as f:
            recorded = re.search(r"SKILL\.md sha256:\s*([0-9a-f]{64})", f.read())
        actual = sha256_file(os.path.join(root, "SKILL.md"))
        if not recorded or recorded.group(1) != actual:
            out.append(Finding("results-claim", rel, 1, "SKILL.md changed after the gate (sha256 differs from METHOD.md)"))
    return out


def newest_method(paths):
    """By version number, since 2.0.10 sorts before 2.0.9 as text."""
    return max(paths, key=lambda p: [int(n) for n in re.findall(r"\d+", os.path.basename(os.path.dirname(p)))])


MEASURED = re.compile(r"<!-- measured -->\n(.*?)<!-- /measured -->", re.S)


def check_measured(root, text):
    """The README's measured block says exactly what the gate allows, and exists only if it allows something."""
    result = os.path.join(root, "evals", "results", "gate.json")
    allowed = []
    if os.path.exists(result):
        with open(result, encoding="utf-8") as f:
            gate = json.load(f)
        allowed = gate["sentences"]
        if allowed and gate["v2_sha256"] != sha256_file(os.path.join(root, "SKILL.md")):
            return [Finding("measured", "evals/results/gate.json", 1, "the result is for another SKILL.md")]
    m = MEASURED.search(text)
    said = [l.strip().lstrip("- ") for l in m.group(1).splitlines() if l.strip()] if m else []
    if said == allowed:
        return []
    line = text[:m.start()].count("\n") + 1 if m else 1
    return [Finding("measured", "README.md", line, "the measured block must hold exactly the %d sentence(s) in evals/results/gate.json" % len(allowed))]


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--job", choices=["skill", "models", "readme", "all"], default="all")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args(argv)
    findings = []
    if args.job in ("skill", "all"):
        with open(os.path.join(args.root, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        with open(os.path.join(args.root, CLAIMS), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        findings += check_skill_text(text) + check_claims(text, rows)
    if args.job in ("models", "all"):
        findings += check_models_files(args.root, tracked_files(args.root))
    if args.job in ("readme", "all"):
        findings += check_readme(args.root)
    for fd in findings:
        print("%s:%d: [%s] %s" % (fd.path, fd.line, fd.rule, fd.msg))
    print("%d finding(s)" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
