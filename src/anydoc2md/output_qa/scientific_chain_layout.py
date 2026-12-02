"""Calibrated geometry predicates shared by chain extraction and readback."""

from dataclasses import dataclass

# Calibrated on one retained display, not calibrated for a broader corpus.
BASELINE_EM = .17
ALIGNMENT_EM = .15
CONTINUATION_MIN_EM = 1.1
CONTINUATION_MAX_EM = 4
ROW_CUT_EM = .03
FENCE_MARGIN_EM = .02
CONDITION_GAP_EM = 1


@dataclass(frozen=True)
class Mark:
    box: tuple
    origin: tuple
    em: float

    @classmethod
    def from_glyph(cls, glyph):
        return cls(glyph["bbox"], glyph["origin"], glyph["size"])

    @property
    def baseline(self):
        return self.origin[1]


def row_split(relations):
    """Return relation indices in each row, and their separation when wrapped."""
    first = min(relations, key=lambda mark: mark.baseline)
    em, y = first.em, first.baseline
    top = tuple(i for i, mark in enumerate(relations) if mark.baseline - y <= em * BASELINE_EM)
    bottom = tuple(i for i in range(len(relations)) if i not in top)
    if not bottom:
        return top, bottom, None
    last = relations[bottom[0]]
    if (
        len(bottom) != 1
        or not any(abs(relations[i].origin[0] - last.origin[0]) <= em * ALIGNMENT_EM for i in top)
        or not CONTINUATION_MIN_EM * em <= last.baseline - y <= CONTINUATION_MAX_EM * em
    ):
        raise ValueError("Ambiguous continuation")
    return top, bottom, last.box[1] - em * ROW_CUT_EM


def condition_edges(opening, closing, body, prefix, relations):
    """Check candidate fences and return the horizontal body margins."""
    if not relations:
        raise ValueError("Qualifier without a chain")
    em, y = opening.em, opening.baseline
    nearby = [g.box[2] for g in prefix if abs(g.baseline - y) <= em * BASELINE_EM]
    left, right = opening.box[2] - em * FENCE_MARGIN_EM, closing.box[0] + em * FENCE_MARGIN_EM
    if abs(y - max(mark.baseline for mark in relations)) > em * BASELINE_EM:
        raise ValueError("Ambiguous qualifier: off the final relation baseline")
    if not nearby or opening.box[0] - max(nearby) < em * CONDITION_GAP_EM:
        raise ValueError("Ambiguous qualifier: not detached from the chain")
    if abs(closing.baseline - y) > em * BASELINE_EM or any(
        abs(g.baseline - y) > em * BASELINE_EM or not left <= g.box[0] <= g.box[2] <= right
        for g in body
    ):
        raise ValueError("Ambiguous qualifier: fences and body are not one baseline")
    return left, right
