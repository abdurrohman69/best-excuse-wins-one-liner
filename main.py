#!/usr/bin/env python3
"""Best Excuse Wins.

A tiny composer that drafts excuses for missing a deadline and writes
the single best one to /output/entry.txt.

The judge brief, in order:
  1. stays on subject: a one-line excuse for missing a deadline;
  2. sounds like a real excuse said out loud, specific voice + detail;
  3. earns the laugh from surprise, understatement or a sharp turn,
     never a stock phrase or an obvious pun;
  4. lands on the first reading;
  5. stays tight: every word carries weight.

Gate: UTF-8 text of 1 to 140 characters, one sentence.
Stdlib only, no network, deterministic.
"""

import os
import re
import sys

MAX_CHARS = 140
OUTPUT_PATH = "/output/entry.txt"

# ---------------------------------------------------------------------------
# Drafts: genuinely different premises, each with an exact time or number
# that works inside the punchline, and a closing verdict that reprices
# the setup. Stock premises (traffic, wifi, alarm, dog ate it) were
# banned before drafting and appear nowhere below.
# ---------------------------------------------------------------------------
CANDIDATES = [
    # Office printer as unwilling confessor: an exact page count, an
    # exact minute, and a duty nobody can argue with until HR arrives.
    "Our printer spat out 214 pages of someone's divorce settlement at "
    "9:03, and I had to guard it until HR arrived at noon.",

    # Toddler, toilet, plumber: the phone comes back still counting
    # down to the deadline it made its owner miss.
    "My toddler flushed my phone at 7:20, and the plumber fished it "
    "out still counting down to this deadline.",

    # Grandmother versus Google, passwords in a church cookbook.
    "My grandmother called at 8:55 to ask if Google was broken, and "
    "you cannot rush a woman who keeps passwords in a church cookbook.",

    # The reply-all lesson that explains its own single recipient.
    "I spent the last hour teaching our intern not to reply-all, "
    "which is why this excuse is only reaching you once.",

    # Keys, badge and dignity locked behind meeting-room glass.
    "I locked my keys, badge, and dignity in the meeting room at "
    "9:03, then watched the deadline pass through the glass.",
]

# Concrete anchors a colleague can picture at once (criterion 2):
# named people, places, objects and institutions, not categories.
CONCRETE = {
    "printer", "pages", "divorce", "settlement", "guard", "hr", "noon",
    "toddler", "flushed", "plumber", "counting", "grandmother",
    "google", "passwords", "church", "cookbook", "intern", "reply-all",
    "keys", "badge", "dignity", "glass",
}

# Turns that reprice the setup in the second half (criterion 3).
TURNS = {
    "guard", "counting", "cannot rush", "only reaching you once",
    "watched the deadline pass",
}

# Stock excuse vocabulary: any hit sinks the draft (criterion 3).
STOCK = {
    "traffic", "wifi", "alarm", "overslept", "dog ate", "crashed",
    "internet was down", "family emergency", "sorry", "apologize",
}


def sentence_count(text):
    """Count sentence-ending marks, ignoring one trailing period."""
    body = text.strip()
    if body.endswith("."):
        body = body[:-1]
    return 1 + len(re.findall(r"[.!?]", body))


def score(text):
    """Score one draft against the judge brief (higher is better)."""
    lowered = text.lower()
    words = set(re.findall(r"[a-z]+(?:-[a-z]+)?", lowered))
    points = 0.0

    if len(text) > MAX_CHARS:
        return -100.0  # over the gate: unusable, however funny
    points += 10.0  # fits the gate
    if sentence_count(text) == 1:
        points += 10.0  # exactly one sentence

    # Criterion 2: exact numbers and clock times that do work.
    points += 6.0 * len(re.findall(r"\d+:\d{2}", text))
    points += 4.0 * len(re.findall(r"\b\d{2,}\b", text))
    points += 2.0 * len(words & CONCRETE)

    # Criterion 2 again: first person, the speaker as the victim.
    # Winners sound like one specific person confessing, not a
    # narrator describing somebody else's bad morning.
    if re.search(r"\b(I|my|our)\b", text):
        points += 5.0
    if re.search(r"\bI (had|spent|locked)\b", text):
        points += 3.0  # the speaker personally pays the cost

    # Criterion 3: a turn in the second half, no stock phrases.
    points += 8.0 * sum(1 for turn in TURNS if turn in lowered)
    points -= 20.0 * sum(1 for phrase in STOCK if phrase in lowered)

    # Criterion 5: tight, but dense enough to carry the scene.
    points -= max(0, len(text) - 125) * 0.2
    points -= max(0, 90 - len(text)) * 0.1
    return points


def choose(candidates):
    """Return (best_text, best_score, ranking) for the drafts."""
    ranked = sorted(
        ((score(text), text) for text in candidates),
        key=lambda pair: pair[0],
        reverse=True,
    )
    return ranked[0][1], ranked[0][0], ranked


def validate(text):
    """The gate, as the sealed scorer states it."""
    if not text or not text.strip():
        raise ValueError("entry is empty or only whitespace")
    if len(text) > MAX_CHARS:
        raise ValueError(f"entry is {len(text)} chars, over the 140 limit")
    if sentence_count(text) != 1:
        raise ValueError("entry must be exactly one sentence")
    return text


def self_check(out_path, entry):
    """Re-read what was written and re-validate it, so a bad write
    fails loudly instead of silently shipping an invalid entry."""
    with open(out_path, encoding="utf-8") as fh:
        written = fh.read()
    if written != entry:
        raise ValueError("written file does not match the validated entry")
    validate(written)
    return len(written)


def main():
    out_path = os.environ.get("ENTRY_OUTPUT", OUTPUT_PATH)
    best, best_score, ranked = choose(CANDIDATES)
    entry = validate(best)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    # No trailing newline: the gate counts the file's characters.
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(entry)

    checked = self_check(out_path, entry)

    print(f"wrote {len(entry)} chars to {out_path} (score {best_score:.1f})")
    print(f"self-check ok: file re-reads as {checked} chars, valid")
    for rank, (points, text) in enumerate(ranked, start=1):
        print(f"  #{rank} [{points:5.1f}] {len(text)} chars: {text}")
    print(entry)
    return 0


if __name__ == "__main__":
    sys.exit(main())
