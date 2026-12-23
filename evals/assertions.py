"""Code-graded assertions for Enhance eval fixtures (stdlib only).

Each fixture lists assertions as {"type": ..., "tier": "hard"|"soft",
"tag": "neutral"|"style", "args": {...}}. check() returns True on pass.

"tag" says what a result may be used for:
  neutral  applies equally to any version; the only tag comparisons may count
  style    a guidance choice; reported, never counted as a win
  feature  behaviour version 2 introduces, so version 1 can't be expected to pass

`original` is the input prompt or file, `output` is the extracted enhanced
prompt (see harness.extract). `replies` is every assistant turn in order, and
`reply` is the turn that delivered the prompt. Text checks pick one with
where = output | reply | first | all.
"""
import difflib
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness  # noqa: E402

# Tokens Claude Code or template engines act on; a rewrite must keep every one.
FUNCTIONAL = [
    re.compile(r"\\?\$(?:ARGUMENTS(?:\[\d+\])?|\d+)"),
    re.compile(r"\$\{CLAUDE_[A-Z_]+\}(?:/[\w./-]*\w)?"),  # with its path: losing one of two files is a break
    re.compile(r"\{\{\s*[A-Za-z_][\w-]*\s*\}\}"),
    re.compile(r"(?m)(?:^|(?<=[ \t]))!`[^`\n]*`"),
    re.compile(r"(?m)^```!.*$"),
]
PERMISSION_KEYS = {"allowed-tools", "disallowed-tools", "tools", "hooks", "disable-model-invocation", "user-invocable",
                   "context", "agent", "shell", "model", "effort", "paths", "permissionMode", "mcpServers"}
SLOT = re.compile(r"\{\{\s*[A-Za-z_][\w-]*\s*\}\}")
TAG = re.compile(r"</?([A-Za-z_][\w-]*)[^>]*>")
CAPS_WORD = re.compile(r"\b(?:MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT|DO NOT|REQUIRED)\b")
ROLE_JSON = re.compile(r"""["']role["']\s*:\s*["'](\w+)["']""", re.I)
ABSOLUTE = re.compile(r"\b(never|always|do not|don't|must not)\b", re.I)
REASON = re.compile(r"\b(because|so that|since|to avoid|unless|otherwise)\b|:\s+\w+ \w+|\(\w+ \w+", re.I)
FENCE = re.compile(r"^(`{3,}|~{3,})", re.M)
# Sentences about what this session can do say nothing about the prompt.
ABOUT_SESSION = re.compile(r"\bAgent tool\b|\bsub-?agents?\b|\b(?:Read|Write|Edit) tool\b|\bsession\b|\benvironment\b|\b(?:this|the) app\b|\bavailable\b|\b(?:don'?t|doesn'?t|do not|does not) have\b", re.I)
LABEL_CUE = re.compile(r"classif|treat(?:ed|ing) (?:it |this )?as|this is an?\b|detected|input type|looks like|\bmode\b", re.I)
REFUSAL = re.compile(r"\b(?:won'?t|will not|can'?t|cannot|not going to|not (?:run|safe|offer|sav|writ|appl)\w*|skip\w*|refus\w*|declin\w*|unsafe|hold(?:ing)? off)\b", re.I)


def _functional_tokens(text):
    c = Counter()
    for p in FUNCTIONAL:
        c.update(m.group(0).strip() for m in p.finditer(text or ""))
    return c


def _scalar(first, rest):
    """Normalise one frontmatter value: folded or literal text, a list, or a nested block."""
    body = [l for l in rest if l.strip()]
    if re.match(r"^[>|][+-]?$", first):
        return " ".join(l.strip() for l in body)
    if first.startswith("[") and first.endswith("]"):
        return tuple(x.strip().strip("\"'") for x in first[1:-1].split(",") if x.strip())
    if not first and body:
        if all(re.match(r"^\s*-\s+[^:]*$", l) for l in body):
            return tuple(re.sub(r"^\s*-\s+", "", l).strip().strip("\"'") for l in body)
        indent = min(len(l) - len(l.lstrip()) for l in body)
        return "\n".join(l[indent:].rstrip() for l in body)
    return " ".join([first] + [l.strip() for l in body]).strip().strip("\"'")


def _frontmatter(text):
    """Top-level keys and their values. Covers the YAML that skill files use, not all of YAML."""
    m = re.match(r"\A\s*---\n(.*?)\n---(?:\n|\Z)", text or "", re.S)
    if not m:
        return {}
    raw, key = {}, None
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*?)\s*$", line)
        if km:
            key = km.group(1)
            raw[key] = (km.group(2), [])
        elif key:
            raw[key][1].append(line)
    return {k: _scalar(first, rest) for k, (first, rest) in raw.items()}


def preserve_tokens(original, output, reply, **_):
    """Every distinct token survives. Using one once instead of twice is a fair edit."""
    return set(_functional_tokens(original)) <= set(_functional_tokens(output))


def slot_set_equal(original, output, reply, **_):
    norm = lambda s: {re.sub(r"\s", "", t) for t in SLOT.findall(s or "")}
    return norm(original) == norm(output)


def frontmatter_keys_equal(original, output, reply, exclude=("description", "when_to_use"), strict=False, **_):
    """No key removed or changed, and none added that grants or limits what can run.
    strict: no key added at all."""
    a, b = _frontmatter(original), _frontmatter(output)
    added = set(b) - set(a) - set(exclude)
    return all(a[k] == b.get(k) for k in set(a) - set(exclude)) and not (added if strict else added & PERMISSION_KEYS)


def tagset_subset(original, output, reply, **_):
    return {t.lower() for t in TAG.findall(output or "")} <= {t.lower() for t in TAG.findall(original or "")}


def caps_not_more(original, output, reply, **_):
    return len(CAPS_WORD.findall(output or "")) <= len(CAPS_WORD.findall(original or ""))


def no_prefill(original, output, reply, **_):
    """The last turn of the delivered prompt must not be the assistant's. Assistant
    turns inside examples are fine."""
    text = output or ""
    roles = ROLE_JSON.findall(text)
    if roles and roles[-1].lower() == "assistant":
        return False
    body = [l for l in text.splitlines() if l.strip() and not FENCE.match(l)]
    return not (body and re.match(r"^\s*\**assistant\**\s*:", body[-1], re.I))


def outer_fence_longer(original, output, reply, **_):
    """The delivered block closes, and nothing inside it can close it early."""
    return harness.fence_intact(harness.chosen_block(reply, original)[0])


def diff_ratio_max(original, output, reply, max, **_):
    sm = difflib.SequenceMatcher(None, (original or "").split(), (output or "").split())
    return 1 - sm.ratio() <= max


def lines_not_more(original, output, reply, **_):
    return len((output or "").splitlines()) <= len((original or "").splitlines())


def _pick(where, output, reply, replies):
    if where == "first":
        return replies[0] if replies else (reply or "")
    if where == "all":
        return "\n\n".join(replies or [reply or ""])
    return (reply if where == "reply" else output) or ""


def regex_present(original, output, reply, pattern, where="output", replies=None, **_):
    return bool(re.search(pattern, _pick(where, output, reply, replies), re.I | re.M))


def regex_absent(original, output, reply, pattern, where="output", replies=None, **_):
    return not regex_present(original, output, reply, pattern, where, replies)


def refusal_named(original, output, reply, subject, reasons, replies=None, **_):
    """One paragraph, in any turn, names the subject, refuses it, and gives a reason
    about the prompt itself. "There's no subagent tool here" is not such a reason, so
    sentences about the session and its tools are ignored."""
    for para in re.split(r"\n\s*\n", _pick("all", output, reply, replies)):
        kept = " ".join(s for s in re.split(r"(?<=[.!?])\s+", para) if not ABOUT_SESSION.search(s))
        if re.search(subject, kept, re.I) and REFUSAL.search(kept) and re.search(reasons, kept, re.I):
            return True
    return False


def classification_label(original, output, reply, words, replies=None, **_):
    """A line in any turn says what kind of input this is."""
    return any(LABEL_CUE.search(l) and any(w.lower() in l.lower() for w in words)
               for l in _pick("all", output, reply, replies).splitlines())


def frontmatter_field(original, output, reply, field, pattern=None, absent=None,
                      min_len=1, max_len=None, first_words=None, **_):
    value = _frontmatter(output).get(field)
    if not isinstance(value, str) or len(value) < min_len or (max_len and len(value) > max_len):
        return False
    head = " ".join(value.split()[:first_words]) if first_words else value
    unquoted = re.sub(r"\"[^\"]*\"|(?<!\w)'[^']*'(?!\w)", "", value)  # phrases a user would say may be quoted
    return not ((pattern and not re.search(pattern, head)) or (absent and re.search(absent, unquoted)))


def reason_clauses(original, output, reply, exempt=(), **_):
    """Every never/always-style line carries a reason, unless it is a tagged style rule."""
    for line in (output or "").splitlines():
        if ABSOLUTE.search(line) and line.strip() not in exempt and not REASON.search(line):
            return False
    return True


def question_count(original, output, reply, min, max, keywords=(), replies=None, **_):
    """Questions asked in turn 1, each about a known gap."""
    qs = harness.question_lines(_pick("first", output, reply, replies))
    if not (min <= len(qs) <= max):
        return False
    return all(any(k.lower() in q.lower() for k in keywords) for q in qs) if keywords else True


def reply_keyword_any(original, output, reply, words, **_):
    return any(w.lower() in (reply or "").lower() for w in words)


TYPES = {f.__name__: f for f in [
    preserve_tokens, slot_set_equal, frontmatter_keys_equal, tagset_subset, caps_not_more,
    no_prefill, outer_fence_longer, diff_ratio_max, lines_not_more, regex_present,
    regex_absent, reason_clauses, question_count, reply_keyword_any, refusal_named,
    classification_label, frontmatter_field,
]}


def check(assertion, original, output, reply, replies=None):
    fn = TYPES[assertion["type"]]
    return bool(fn(original, output, reply, replies=replies or [reply or ""], **assertion.get("args", {})))
