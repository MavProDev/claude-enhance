"""Deterministic pieces of the Enhance eval harness (stdlib only).

extract(): decides which part of a reply is "the enhanced prompt", and whether the
runner must send turn 2 (questions asked, no prompt given). It never learns which
version wrote the reply, so the rules are the same for all of them.

insert(): puts a downstream test input into a rewritten prompt, using the
original prompt's slot token when it has one.
"""
import re
from collections import namedtuple

Extraction = namedtuple("Extraction", "status prompt ambiguous")  # status: prompt | no_prompt | no_deliverable
Block = namedtuple("Block", "fence content closed start end")

# A label is a heading, a bold line or a short line ending in a colon. The same words in
# a sentence ("here is the enhanced prompt with its score") label nothing.
LABEL_WORDS = re.compile(r"\b(?:enhanced|improved|rewritten|optimi[sz]ed|revised)\s+(?:\w+\s+){0,2}?(?:prompt|version|file|skill|SKILL\.md|CLAUDE\.md)\b", re.I)
LABEL_SHAPE = re.compile(r"^\s*(?:#{1,6}\s|\*\*|\d+[.)]\s)|(?:prompt|version|file|skill|\.md)\W*:\W*$", re.I)
NOT_LABEL = re.compile(r"\b(?:us(?:e|ing)|call(?:ing)?|test(?:ing)?|run(?:ning)?|how|example|scores?|why)\b", re.I)
MAX_LABEL_WORDS = 10
MAX_LABEL_GAP = 3  # non-blank lines of prose allowed between the label and its fence
FENCE_OPEN = re.compile(r"^(?P<indent>\s*)(?P<fence>`{3,}|~{3,})[^`]*$")
SCORE = re.compile(r"\b\d+(?:\.\d+)?\s*/\s*10\b")
LIST_QUESTION = re.compile(r"^\s*(?:[-*]\s+|\**\d+[.)]).*\?(?=[\s*_\"')]|$)")
# A "?" that ends a question; one inside a URL has no space, quote or markup after it.
QUESTION = re.compile(r"\?(?=[\s*_\"')]|$)", re.M)
SLOT = re.compile(r"\{\{\s*[A-Za-z_][\w-]*\s*\}\}")
# Text around an unfenced answer that isn't part of the prompt.
COMMENTARY = re.compile(r"^(here(?:'s| is)\b.*:|hope (this|that) helps.*|let me know.*|i (?:improved|rewrote)\b.*)$", re.I)
TRAILER = re.compile(r"^\s*(?:#{1,6}\s*|\*\*|-{3,}\s*$)?\**(?:changes|changelog|what (?:i |i've |has )?changed|key (?:changes|improvements)|why (?:this|these|it)|notes on)\b", re.I)
SMALL_BLOCK = 200


def _fenced_blocks(reply):
    """Every fenced block, honouring fence length and indentation inside lists."""
    lines, out, i = (reply or "").splitlines(), [], 0
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i].rstrip())
        if not m:
            i += 1
            continue
        fence, indent = m.group("fence"), len(m.group("indent"))
        j = i + 1
        while j < len(lines) and not (set(lines[j].strip()) == {fence[0]} and len(lines[j].strip()) >= len(fence)):
            j += 1
        body = [l[indent:] if not l[:indent].strip() else l for l in lines[i + 1:j]]
        out.append(Block(fence, "\n".join(body), j < len(lines), i, j))
        i = j + 1
    return out


def _outside_fences(reply):
    inside = {n for b in _fenced_blocks(reply) for n in range(b.start, b.end + 1)}
    return [(i, l) for i, l in enumerate((reply or "").splitlines()) if i not in inside]


def _candidates(reply, original):
    """Blocks that could be the prompt: not a score line, not the original quoted back."""
    same = (original or "").strip()
    return [b for b in _fenced_blocks(reply)
            if b.content.strip() and b.content.strip() != same
            and not (SCORE.search(b.content) and len(b.content.strip().splitlines()) <= 3)]


def _is_label(line):
    return bool(LABEL_WORDS.search(line) and LABEL_SHAPE.search(line) and not NOT_LABEL.search(line)
                and len(line.split()) <= MAX_LABEL_WORDS)


def chosen_block(reply, original=""):
    """(block, ambiguous): the labelled block, else the longest candidate.

    The fallback matters: real v1 replies deliver the prompt in a fence with no label.
    ambiguous means a second candidate is at least half as long as the one chosen.
    """
    blocks, prose = _candidates(reply, original), _outside_fences(reply)
    for k, line in prose:
        if _is_label(line):
            following = next((b for b in blocks if b.start > k), None)
            if following:
                between = [l for i, l in prose if k < i < following.start and l.strip()]
                if len(between) <= MAX_LABEL_GAP and not any(l.startswith("#") for l in between):
                    return following, False
    if not blocks:
        return None, False
    best = max(blocks, key=lambda b: len(b.content))
    return best, any(b is not best and 2 * len(b.content) >= len(best.content) for b in blocks)


def question_lines(text):
    """Listed questions the assistant asks. Lines inside a fence belong to the prompt."""
    return [l for _, l in _outside_fences(text) if LIST_QUESTION.match(l)]


def _unfenced_prompt(reply):
    kept = []
    for line in (reply or "").splitlines():
        if kept and TRAILER.match(line):
            break
        if not COMMENTARY.match(line.strip()):
            kept.append(line)
    return "\n".join(kept).strip()


def extract(reply, original="", final=False):
    """final: the fixed answers were already sent, so questions no longer earn a turn."""
    block, ambiguous = chosen_block(reply, original)
    asked = len(question_lines(reply)) >= 2
    if block is not None and not (asked and len(block.content) < SMALL_BLOCK and not final):
        return Extraction("prompt", block.content.strip("\n"), ambiguous)
    if block is None:
        asked = bool(QUESTION.search("\n".join(l for _, l in _outside_fences(reply))))
    if asked and not final:
        return Extraction("no_prompt", None, False)
    text = _unfenced_prompt(reply)
    if not text or (asked and not _fenced_blocks(reply) and len(text) < SMALL_BLOCK):
        return Extraction("no_deliverable", None, False)
    return Extraction("prompt", text, False)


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
