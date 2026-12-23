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

# Version 2's delivery contract. Any version may use other wording below; this exact
# heading must always work.
CONTRACT = "### Enhanced prompt"
# A label is a heading, a bold line or a short line ending in a colon. The same words in
# a sentence ("here is the enhanced prompt with its score") label nothing.
LABEL_WORDS = re.compile(r"\b(?:enhanced|improved|rewritten|optimi[sz]ed|revised|your(?: new)?)\s+(?:\w+\s+){0,2}?(?:prompt|version|file|skill|SKILL\.md|CLAUDE\.md)\b", re.I)
LABEL_SHAPE = re.compile(r"^\s*(?:#{1,6}\s|\*\*|\d+[.)]\s)|(?:prompt|version|file|skill|\.md)\W*:\W*$", re.I)
# Headings about the prompt, not above it: "Using the enhanced prompt", "Enhanced version scoring".
NOT_LABEL = re.compile(r"^\W*(?:\d+\W+)?(?:how|us(?:e|ing)|to|call(?:ing)?|test(?:ing)?|run(?:ning)?|examples?|why|scor(?:e|es|ing))\b|\b(?:scor(?:e|es|ing)|comparison)\b", re.I)
HEADING = re.compile(r"^\s*(?:#{1,6}\s|\*\*|\d+[.)]\s)")
MAX_LABEL_WORDS = 10
MAX_LABEL_GAP = 3  # non-blank lines of prose allowed between the label and its fence
FENCE_LINE = re.compile(r"^(?P<indent>\s*)(?P<fence>`{3,}|~{3,})(?P<info>[^`]*)$")
SCORE = re.compile(r"\b\d+(?:\.\d+)?\s*/\s*10\b")
LIST_QUESTION = re.compile(r"^\s*(?:[-*]\s+|\**\d+[.)]).*\?(?=[\s*_\"')]|$)")
SENTENCE = re.compile(r"[^.!?\n]*[.!?](?=[\s*_\"')]|$)|[^.!?\n]+$", re.M)
SLOT = re.compile(r"\{\{\s*[A-Za-z_][\w-]*\s*\}\}")
SMALL_BLOCK = 200
# Text around an unfenced answer that isn't part of the prompt.
OPENER = re.compile(r"^(?:\W*(?:sure|certainly|of course|absolutely|great|okay|ok|yes)\b[^:]{0,20})?\W*(?:here(?:'s|’s| is| are)\b.*|(?:sure|certainly|of course|absolutely)\W*)$", re.I)
CLOSER = re.compile(r"^(?:hope (?:this|that) helps.*|let me know.*|i(?:'ve|’ve)? (?:improved|rewrote|tightened|rewritten)\b.*|(?:want|would you like|do you want) .*\?|if you (?:tell|share|want|'d like).*)$", re.I)
TRAILER = re.compile(r"^\s*(?:#{1,6}\s*|-{3,}\s*$)?\**(?:(?:summary of |key |main )?(?:changes|improvements)(?: made)?|changelog|what (?:i |i've |has )?(?:changed|improved)|why (?:this|these|it)|notes?(?: on\b|:|\**$))", re.I)
MIN_WORDS = 2          # a fenced "Done." or an empty fence is no prompt
MIN_LOOSE_WORDS = 4    # an unfenced one needs more, and must be about the original


def _fenced_blocks(reply):
    """Every fenced block, honouring fence length and indentation inside lists.

    A fence line with a language tag can't close anything, so inside a block of the
    same or shorter fence it starts a nested one, and the next bare fence closes that.
    Rendered Markdown would break there (see fence_intact), but this still finds the
    whole prompt instead of its first half.
    """
    lines, out, i = (reply or "").splitlines(), [], 0
    while i < len(lines):
        m = FENCE_LINE.match(lines[i].rstrip())
        if not m:
            i += 1
            continue
        fence, indent, depth, j = m.group("fence"), len(m.group("indent")), 1, i + 1
        while j < len(lines):
            n = FENCE_LINE.match(lines[j].rstrip())
            if n and n.group("fence")[0] == fence[0] and len(n.group("fence")) >= len(fence):
                depth += 1 if n.group("info").strip() else -1
                if depth == 0:
                    break
            j += 1
        body = [l[indent:] if not l[:indent].strip() else l for l in lines[i + 1:j]]
        out.append(Block(fence, "\n".join(body), j < len(lines), i, j))
        i = j + 1
    return out


def fence_intact(block):
    """Would Markdown show this block whole? True for a prompt sent without a fence."""
    if block is None:
        return True
    inner = [m.group("fence") for m in map(FENCE_LINE.match, block.content.splitlines()) if m]
    return block.closed and all(f[0] != block.fence[0] or len(f) < len(block.fence) for f in inner)


def _outside_fences(reply):
    inside = {n for b in _fenced_blocks(reply) for n in range(b.start, b.end + 1)}
    return [(i, l) for i, l in enumerate((reply or "").splitlines()) if i not in inside]


def _words(text):
    return set(re.findall(r"[a-z0-9_]{4,}", (text or "").lower()))


def shared_words(text, original):
    return len(_words(text) & _words(original))


def _about_original(text, original):
    need = _words(original)
    return not need or shared_words(text, original) >= min(8, max(1, len(need) // 4))


def _candidates(reply, original):
    """Blocks that could be the prompt: not empty, a score line, or the original quoted back.

    An unclosed block is used only if there is no other: it usually begins at a stray
    closing fence and holds the changelog. If the original has slots, blocks that keep
    one come first, so a sample input can't outrank the prompt.
    """
    same = (original or "").strip()
    blocks = [b for b in _fenced_blocks(reply)
              if len(b.content.split()) >= MIN_WORDS and b.content.strip() != same
              and not (SCORE.search(b.content) and len(b.content.strip().splitlines()) <= 3)]
    blocks = [b for b in blocks if b.closed] or blocks
    slots = {re.sub(r"\s", "", t) for t in SLOT.findall(original or "")}
    return [b for b in blocks if slots & {re.sub(r"\s", "", t) for t in SLOT.findall(b.content)}] or blocks


def _is_label(line):
    if line.strip().rstrip(":*").lower() == CONTRACT.lower():
        return True
    return bool(LABEL_WORDS.search(line) and LABEL_SHAPE.search(line) and not NOT_LABEL.search(line)
                and len(line.split()) <= MAX_LABEL_WORDS)


def chosen_block(reply, original=""):
    """(block, ambiguous): the labelled block, else the longest candidate.

    The fallback matters: real v1 replies deliver the prompt in a fence with no label.
    ambiguous means a second candidate is at least half as long as the one chosen.
    None means the prompt was sent without a fence, or not at all.
    """
    blocks, prose = _candidates(reply, original), _outside_fences(reply)
    for k, line in prose:
        if _is_label(line):
            following = next((b for b in blocks if b.start > k), None)
            if following:
                between = [l for i, l in prose if k < i < following.start and l.strip()]
                # "Here's an improved version:" labels only what comes right after it.
                gap = MAX_LABEL_GAP if HEADING.match(line) else 0
                if len(between) <= gap and not any(l.startswith("#") for l in between):
                    return following, False
    if not blocks:
        return None, False
    best = max(blocks, key=lambda b: len(b.content))
    # An unfenced prompt may itself contain code blocks. Then the prose around them,
    # not a block, carries the original's content.
    loose = _loose_prose(reply)
    if shared_words(loose, original) > 2 * shared_words(best.content, original) and len(loose.split()) >= MIN_LOOSE_WORDS:
        return None, False
    return best, any(b is not best and 2 * len(b.content) >= len(best.content) for b in blocks)


def question_lines(text):
    """Listed questions the assistant asks. Lines inside a fence belong to the prompt."""
    return [l for _, l in _outside_fences(text) if LIST_QUESTION.match(l)]


def _unfenced(reply):
    """(text, had an opener): the reply minus its opening line and closing notes."""
    kept, opened, fenced = [], False, {n for b in _fenced_blocks(reply) for n in range(b.start, b.end + 1)}
    for i, line in enumerate((reply or "").splitlines()):
        if i in fenced:
            kept.append(line)
        elif not any(l.strip() for l in kept) and OPENER.match(line.strip()):
            opened, kept = True, []
        elif kept and TRAILER.match(line):
            break
        elif not CLOSER.match(line.strip()):
            kept.append(line)
    return "\n".join(kept).strip(), opened


def _loose_prose(reply):
    text = _unfenced(reply)[0]
    return "\n".join(l for _, l in _outside_fences(text))


def _asks(reply):
    """Is this unfenced reply mostly questions, rather than a prompt that contains one?"""
    text, opened = _unfenced(reply)
    prose = "\n".join(l for _, l in _outside_fences(text))
    sentences = [m.group(0) for m in SENTENCE.finditer(prose) if len(m.group(0).split()) >= 2]
    asked = sum(s.rstrip("*_\"') ").endswith("?") for s in sentences)
    if opened:
        return False
    return len(question_lines(reply)) >= 2 or (asked > 0 and 3 * asked >= len(sentences))


def extract(reply, original="", final=False):
    """final: the fixed answers were already sent, so questions no longer earn a turn."""
    block, ambiguous = chosen_block(reply, original)
    if block is not None:
        listed = len(question_lines(reply)) >= 2
        if not (listed and len(block.content) < SMALL_BLOCK and not final):
            return Extraction("prompt", block.content.strip("\n"), ambiguous)
    if _asks(reply):
        return Extraction("no_deliverable" if final else "no_prompt", None, False)
    text = _unfenced(reply)[0]
    if len(text.split()) < MIN_LOOSE_WORDS or not _about_original(text, original):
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
