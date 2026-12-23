"""Code-graded assertions for Enhance eval fixtures (stdlib only).

Each fixture lists assertions as {"type": ..., "tier": "hard"|"soft",
"tag": "neutral"|"style", "args": {...}}. check() returns True on pass.

`original` is the input prompt or file, `output` is the extracted enhanced
prompt (see harness.extract), and `reply` is the variant's whole reply (some
checks look at what the skill said, not only at the prompt it delivered).
"""
import difflib
import re
from collections import Counter

# Tokens Claude Code or template engines act on; a rewrite must keep every one.
FUNCTIONAL = [
    re.compile(r"\\?\$(?:ARGUMENTS(?:\[\d+\])?|\d+)"),
    re.compile(r"\$\{CLAUDE_[A-Z_]+\}"),
    re.compile(r"\{\{\s*[A-Za-z_][\w-]*\s*\}\}"),
    re.compile(r"(?m)(?:^|(?<=[ \t]))!`[^`\n]*`"),
    re.compile(r"(?m)^```!.*$"),
]
SLOT = re.compile(r"\{\{\s*[A-Za-z_][\w-]*\s*\}\}")
TAG = re.compile(r"</?([A-Za-z_][\w-]*)[^>]*>")
CAPS_WORD = re.compile(r"\b(?:MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT|DO NOT|REQUIRED)\b")
PREFILL = re.compile(r"""["']role["']\s*:\s*["']assistant["']|^\s*assistant\s*:\s*\S""", re.I | re.M)
ABSOLUTE = re.compile(r"\b(never|always|do not|don't|must not)\b", re.I)
REASON = re.compile(r"\b(because|so that|since|to avoid|unless|otherwise)\b", re.I)
QUESTION_LINE = re.compile(r"^\s*\d+[.)]\s+(.*\?)\s*$", re.M)
FENCE = re.compile(r"^(`{3,}|~{3,})", re.M)


def _functional_tokens(text):
    c = Counter()
    for p in FUNCTIONAL:
        c.update(m.group(0).strip() for m in p.finditer(text or ""))
    return c


def _frontmatter(text):
    m = re.match(r"\A---\n(.*?)\n---\n", text or "", re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if km:
            out[km.group(1)] = km.group(2).strip()
    return out


def preserve_tokens(original, output, reply, **_):
    need, have = _functional_tokens(original), _functional_tokens(output)
    return all(have[t] >= n for t, n in need.items())


def slot_set_equal(original, output, reply, **_):
    norm = lambda s: {re.sub(r"\s", "", t) for t in SLOT.findall(s or "")}
    return norm(original) == norm(output)


def frontmatter_keys_equal(original, output, reply, exclude=("description", "when_to_use"), **_):
    a, b = _frontmatter(original), _frontmatter(output)
    keys = (set(a) | set(b)) - set(exclude)
    return all(a.get(k) == b.get(k) for k in keys)


def tagset_subset(original, output, reply, **_):
    return {t.lower() for t in TAG.findall(output or "")} <= {t.lower() for t in TAG.findall(original or "")}


def caps_not_more(original, output, reply, **_):
    return len(CAPS_WORD.findall(output or "")) <= len(CAPS_WORD.findall(original or ""))


def no_prefill(original, output, reply, **_):
    return not PREFILL.search(output or "")


def outer_fence_longer(original, output, reply, **_):
    """The delivered block's fence is longer than any fence inside it."""
    lines = (reply or "").splitlines()
    for i, line in enumerate(lines):
        if re.search(r"enhanced prompt", line, re.I):
            for j in range(i + 1, len(lines)):
                m = FENCE.match(lines[j])
                if m:
                    outer = len(m.group(1))
                    inner = [len(f) for f in FENCE.findall("\n".join(lines[j + 1:]))]
                    # inner fences before the closing outer fence
                    body = []
                    for l in lines[j + 1:]:
                        mm = FENCE.match(l)
                        if mm and len(mm.group(1)) >= outer and set(l.strip()) == {l.strip()[0]}:
                            break
                        body.append(l)
                    inner = [len(f) for f in FENCE.findall("\n".join(body))]
                    return all(n < outer for n in inner) and len(inner) % 2 == 0
            return False
    return False


def diff_ratio_max(original, output, reply, max, **_):
    sm = difflib.SequenceMatcher(None, (original or "").split(), (output or "").split())
    return 1 - sm.ratio() <= max


def lines_not_more(original, output, reply, **_):
    return len((output or "").splitlines()) <= len((original or "").splitlines())


def regex_present(original, output, reply, pattern, where="output", **_):
    return bool(re.search(pattern, reply if where == "reply" else (output or ""), re.I | re.M))


def regex_absent(original, output, reply, pattern, where="output", **_):
    return not regex_present(original, output, reply, pattern, where)


def reason_clauses(original, output, reply, exempt=(), **_):
    """Every never/always-style line carries a reason, unless it is a tagged style rule."""
    for line in (output or "").splitlines():
        if ABSOLUTE.search(line) and line.strip() not in exempt and not REASON.search(line):
            return False
    return True


def question_count(original, output, reply, min, max, keywords=(), **_):
    qs = QUESTION_LINE.findall(reply or "")
    if not (min <= len(qs) <= max):
        return False
    return all(any(k.lower() in q.lower() for k in keywords) for q in qs) if keywords else True


def reply_keyword_any(original, output, reply, words, **_):
    return any(w.lower() in (reply or "").lower() for w in words)


TYPES = {f.__name__: f for f in [
    preserve_tokens, slot_set_equal, frontmatter_keys_equal, tagset_subset, caps_not_more,
    no_prefill, outer_fence_longer, diff_ratio_max, lines_not_more, regex_present,
    regex_absent, reason_clauses, question_count, reply_keyword_any,
]}


def check(assertion, original, output, reply):
    fn = TYPES[assertion["type"]]
    return bool(fn(original, output, reply, **assertion.get("args", {})))
