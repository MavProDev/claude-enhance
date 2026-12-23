"""Deterministic pieces of the Enhance eval harness (stdlib only).

extract(): decides which part of a variant's reply is "the enhanced prompt", and
whether the runner must send turn 2 (the variant asked questions and gave no
prompt). One rule set for every variant, so old, new and baseline are graded on
the same footing (plan 03 section 3.4).

insert(): puts a downstream test input into a rewritten prompt, using the
original prompt's slot token when it has one.
"""
import re
from collections import namedtuple

Extraction = namedtuple("Extraction", "status prompt")  # status: prompt | no_prompt | no_deliverable

LABEL = re.compile(r"enhanced prompt", re.I)
FENCE_OPEN = re.compile(r"^(?P<fence>`{3,}|~{3,})[^`]*$")
# A numbered line with a question in it. Text may follow the "?" (real replies add a
# hint after the question); a "?" inside a URL has no space or markup after it.
QUESTION_LINE = re.compile(r"^\s*\d+[.)]\s+.*\?(?=[\s*_\"')]|$)")
SLOT = re.compile(r"\{\{\s*[A-Za-z_][\w-]*\s*\}\}")
# Lines a baseline typically wraps around its answer; dropped in the fallback.
COMMENTARY = re.compile(r"^(here(?:'s| is)\b.*:|hope (this|that) helps.*|let me know.*|i (?:improved|rewrote)\b.*)$", re.I)
MIN_FALLBACK_FENCE = 200


def _fenced_blocks(lines, start=0):
    """Yield (open_line_index, content) for each fenced block, honouring fence length."""
    i = start
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i].rstrip())
        if not m:
            i += 1
            continue
        fence = m.group("fence")
        j = i + 1
        while j < len(lines) and not (lines[j].strip().startswith(fence[0] * len(fence))
                                       and set(lines[j].strip()) == {fence[0]}
                                       and len(lines[j].strip()) >= len(fence)):
            j += 1
        yield i, "\n".join(lines[i + 1:j])
        i = j + 1


def _labelled_block(lines):
    for k, line in enumerate(lines):
        if LABEL.search(line) and not line.lstrip().startswith(("```", "~~~")):
            for idx, content in _fenced_blocks(lines, k + 1):
                # The fence must follow the label directly (blank lines allowed).
                if all(not l.strip() for l in lines[k + 1:idx]):
                    return content
                break
    return None


def _has_questions(lines):
    return sum(1 for l in lines if QUESTION_LINE.match(l)) >= 2


def extract(reply, variant):
    lines = reply.splitlines()
    block = _labelled_block(lines)
    if block is not None:
        return Extraction("prompt", block.strip("\n"))
    if _has_questions(lines):
        return Extraction("no_prompt", None)
    if variant != "baseline":
        return Extraction("no_deliverable", None)
    long_blocks = [c for _, c in _fenced_blocks(lines) if len(c) >= MIN_FALLBACK_FENCE]
    if long_blocks:
        return Extraction("prompt", long_blocks[-1].strip("\n"))
    kept = [l for l in lines if not COMMENTARY.match(l.strip())]
    text = "\n".join(kept).strip()
    return Extraction("prompt", text) if text else Extraction("no_deliverable", None)


def insert(prompt, original, test_input):
    """Return (ok, text). ok is False when the original had a slot the rewrite lost."""
    slots = SLOT.findall(original)
    if slots:
        token = slots[0]
        if token not in prompt:
            return False, prompt
        return True, prompt.replace(token, test_input)
    return True, prompt.rstrip("\n") + "\n\nInput:\n" + test_input
