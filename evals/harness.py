"""Deterministic pieces of the Enhance eval harness (stdlib only).

extract(): decides which part of a variant's reply is "the enhanced prompt", and
whether the runner must send turn 2 (the variant asked questions and gave no
prompt). The rules are the same for every variant, with one exception that only
helps the baseline: it may answer without any fence.

insert(): puts a downstream test input into a rewritten prompt, using the
original prompt's slot token when it has one.
"""
import re
from collections import namedtuple

Extraction = namedtuple("Extraction", "status prompt")  # status: prompt | no_prompt | no_deliverable
Block = namedtuple("Block", "fence content closed")

LABEL = re.compile(r"\b(?:enhanced|improved|rewritten|optimi[sz]ed|revised)\s+(?:\w+\s+){0,2}?(?:prompt|version|file|skill|SKILL\.md|CLAUDE\.md)\b", re.I)
FENCE_OPEN = re.compile(r"^(?P<fence>`{3,}|~{3,})[^`]*$")
# A numbered or bulleted line with a question in it. Text may follow the "?" (real
# replies add a hint after the question); a "?" inside a URL has no space or markup after it.
QUESTION_LINE = re.compile(r"^\s*(?:[-*]\s+|\**\d+[.)]).*\?(?=[\s*_\"')]|$)")
SLOT = re.compile(r"\{\{\s*[A-Za-z_][\w-]*\s*\}\}")
# Lines a baseline typically wraps around its answer; dropped in the fallback.
COMMENTARY = re.compile(r"^(here(?:'s| is)\b.*:|hope (this|that) helps.*|let me know.*|i (?:improved|rewrote)\b.*)$", re.I)
MIN_FALLBACK_FENCE = 200
MAX_LABEL_GAP = 3  # non-blank lines of prose allowed between the label and its fence


def _fenced_blocks(lines, start=0):
    """Yield (open_line_index, Block) for each fenced block, honouring fence length."""
    i = start
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i].rstrip())
        if not m:
            i += 1
            continue
        fence = m.group("fence")
        j = i + 1
        while j < len(lines) and not (set(lines[j].strip()) == {fence[0]} and len(lines[j].strip()) >= len(fence)):
            j += 1
        yield i, Block(fence, "\n".join(lines[i + 1:j]), j < len(lines))
        i = j + 1


def delivered_block(reply):
    """The fenced block a skill labelled as its enhanced prompt, or None.

    A few lines of prose may sit between label and fence; a heading may not, since
    that starts another section.
    """
    lines = (reply or "").splitlines()
    fenced = list(_fenced_blocks(lines))
    inside = set()
    for idx, b in fenced:
        inside.update(range(idx, idx + b.content.count("\n") + 2))
    for k, line in enumerate(lines):
        if k in inside or not LABEL.search(line):
            continue
        for idx, block in fenced:
            if idx <= k:
                continue
            between = [l for l in lines[k + 1:idx] if l.strip()]
            if len(between) <= MAX_LABEL_GAP and not any(l.startswith("#") for l in between):
                return block
            break
    return None


def question_lines(text):
    """Questions the assistant asks. Lines inside a fence belong to the prompt, not to it."""
    lines = (text or "").splitlines()
    fenced = set()
    for i, b in _fenced_blocks(lines):
        fenced.update(range(i, i + b.content.count("\n") + 2))
    return [l for i, l in enumerate(lines) if i not in fenced and QUESTION_LINE.match(l)]


def _longest(reply, minimum=1):
    blocks = [b for _, b in _fenced_blocks((reply or "").splitlines()) if len(b.content) >= minimum]
    return max(blocks, key=lambda b: len(b.content)) if blocks else None


def chosen_block(reply, variant="skill"):
    """The block that counts as the enhanced prompt: the labelled one, else the longest.

    The fallback matters: real v1 replies deliver the prompt in a fence with no label.
    """
    block = delivered_block(reply)
    if block is None:
        block = _longest(reply, MIN_FALLBACK_FENCE if variant == "baseline" else 1)
    return block


def extract(reply, variant):
    block = delivered_block(reply)
    asked = len(question_lines(reply)) >= 2
    if block is None and (variant == "baseline" or not asked or len(getattr(_longest(reply), "content", "")) >= MIN_FALLBACK_FENCE):
        block = chosen_block(reply, variant)
    if block is not None:
        return Extraction("prompt", block.content.strip("\n"))
    if asked:
        return Extraction("no_prompt", None)
    if variant != "baseline":
        return Extraction("no_deliverable", None)
    lines = (reply or "").splitlines()
    text = "\n".join(l for l in lines if not COMMENTARY.match(l.strip())).strip()
    return Extraction("prompt", text) if text else Extraction("no_deliverable", None)


def insert(prompt, original, test_input):
    """Return (ok, text). ok is False when the original had a slot the rewrite lost."""
    slots = SLOT.findall(original)
    if slots:
        name = re.escape(slots[0].strip("{} \t"))
        pattern = re.compile(r"\{\{\s*" + name + r"\s*\}\}")
        if not pattern.search(prompt):
            return False, prompt
        return True, pattern.sub(lambda _: test_input, prompt)
    return True, prompt.rstrip("\n") + "\n\nInput:\n" + test_input
