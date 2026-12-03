"""Conservative glyph-level math runs, independent of witness annotations."""

import re
from collections import defaultdict
from dataclasses import dataclass

from anydoc2md.output_qa.scientific_radical import union

OPERATORS = frozenset("=<>≤≥≠+−-±×÷∈∉∼≈∝/")
CONNECTORS = frozenset("=<>≤≥≠+−-±×÷")
FENCES = frozenset("()[]{}")
SYMBOLS = frozenset("√∛∜∑∫∞∴̸̂")  # includes combining hat and solidus
_MATH_FACE = re.compile(r"(?:CM(?:R|MI|SY|EX)\d|MSBM\d|Math|STIX.*Math)", re.IGNORECASE)
_NAMED = {"sin", "cos", "tan", "log", "ln"}


@dataclass(frozen=True)
class Run:
    glyphs: tuple
    bbox: tuple
    text: str
    inline: bool
    seeded: bool
    textual: bool = False


def _math_face(glyph):
    return bool(_MATH_FACE.search(glyph["font"]))


def _run(glyphs, inline, textual=False):
    text = "".join(g["text"] for g in glyphs)
    seed = any(c in (OPERATORS | SYMBOLS) for c in text) or (
        any(c.isalpha() for c in text) and any(c.isdigit() for c in text)
    ) or (
        "(" in text and ")" in text and any(c.isalpha() for c in text)
        and any(_math_face(g) for g in glyphs)
    )
    return Run(tuple(glyphs), union(*(g["bbox"] for g in glyphs)), text, inline, seed, textual)


def _words(line):
    """Separate prose runs, including hyphenated identifiers and labels."""
    words, pending = [], []
    for glyph in line:
        if pending and (
            glyph["bbox"][0] - pending[-1]["bbox"][2] > .16 * glyph["size"]
            or _math_face(glyph) != _math_face(pending[-1])
        ):
            words.append(pending)
            pending = []
        if _math_face(glyph):
            if pending:
                words.append(pending)
                pending = []
            words.append([glyph])
        else:
            pending.append(glyph)
    return words + ([pending] if pending else [])


def _plain_word(glyphs):
    text = "".join(g["text"] for g in glyphs)
    if _math_face(glyphs[0]):
        return False
    if re.fullmatch(r"[A-Za-z0-9]+[.-][A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*", text):
        return len(text) > 3 and (
            all(c in "0123456789.-" for c in text)
            or ("-" in text and any(len(part) > 1 for part in text.split("-")))
        )
    return bool(re.search(r"[A-Za-z]{2,}", text)) and text not in _NAMED


def _compatible(a, b):
    em = max(a["size"], b["size"])
    if b["bbox"][0] - a["bbox"][2] > em * .72:
        return False
    rise = abs(a["origin"][1] - b["origin"][1])
    if rise <= em * .25:
        return True
    large, small = sorted((a, b), key=lambda g: g["size"], reverse=True)
    return (
        rise <= em * .82 and (
            (small["text"].isdigit() and small["size"] <= .86 * em
             and small["origin"][1] < large["origin"][1])
            or a["text"] in FENCES or b["text"] in FENCES
            or a["text"] in SYMBOLS or b["text"] in SYMBOLS
        )
    )


def _allowed(glyph):
    text = glyph["text"]
    return len(text) == 1 and (
        text.isalnum() or text in OPERATORS | FENCES | SYMBOLS
        or (_math_face(glyph) and text in ",;:")
    )


def _line_runs(line):
    words = _words(line)
    prose = any(_plain_word(word) for word in words)
    if len(words) == 1 and prose and all(g["text"].isalpha() for g in line):
        # A single native word can be a denominator label, but not a seed.
        return [_run(line, False, textual=True)]
    runs, pending = [], []
    for word in words:
        if _plain_word(word):
            if pending:
                runs.append(_run(pending, prose))
            pending = []
            continue
        for glyph in word:
            allowed = _allowed(glyph)
            if pending and (not allowed or not _compatible(pending[-1], glyph)):
                runs.append(_run(pending, prose))
                pending = []
            if allowed:
                pending.append(glyph)
    return runs + ([_run(pending, prose)] if pending else [])


def make_runs(blocks):
    lines = defaultdict(list)
    for block in blocks:
        for glyph in block["glyphs"]:
            if glyph["direction"] == (1.0, 0.0) and glyph["visibility"] != "invisible":
                lines[tuple(glyph["id"][:2])].append(glyph)
    return [
        run for line in lines.values()
        for run in _line_runs(sorted(line, key=lambda g: g["origin"][0]))
    ]
