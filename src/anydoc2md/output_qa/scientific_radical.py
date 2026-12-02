"""Spatial radical nodes composed by the bounded expression parser."""

from dataclasses import dataclass

ROOT = "\u221a"
# The sign's joining tip can extend slightly past the radicand's metric
# left edge even with disjoint ink. This is not a paint-overlap exemption.
_MAX_JOIN_SIDE_OVERLAP_EM = 0.04


def union(*boxes):
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def render_root(index, child):
    return r"\sqrt" + (f"[{index}]" if index else "") + "{" + child + "}"


def sign_contact(sign, bar):
    width = sign[2] - sign[0]
    return (
        abs(bar[0] - sign[2]) <= width * 0.14 and abs(bar[1] - sign[1]) <= width * 0.22
    )


def index_position(sign, bar, index):
    width = sign[2] - sign[0]
    return (
        sign[0] <= index[0] < index[2] <= bar[0] - width * 0.1
        and bar[1] - 0.8 * width <= index[1] <= bar[1] + 0.2 * width
    )


def covers_child(sign, bar, child):
    width = sign[2] - sign[0]
    return (
        abs(child[0] - bar[0]) <= width * 0.25
        and abs(child[2] - bar[2]) <= width * 0.25
        and bar[1] <= child[1] <= bar[1] + width * 1.25
        and child[3] <= bar[1] + width * 5
    )


@dataclass(frozen=True)
class Radical:
    sign: int
    index: int | None
    degree: str | None
    vinculum: object
    radicand: object
    bbox: tuple
    outline: dict | None = None

    @property
    def latex(self):
        return render_root(self.degree, self.radicand.latex)

    def evidence(self):
        return {
            "kind": "radical",
            "sign": self.sign,
            "index": self.index,
            "degree": self.degree,
            "bar": {"seqno": self.vinculum.seqno, "bbox": self.vinculum.bbox},
            "radicand": self.radicand.evidence(),
        } | ({"outline": self.outline} if self.outline is not None else {})


def root_candidate(glyphs, bars, sign, bar, descend):
    owner, root = sign
    em = root["size"]
    root_box = root["bbox"]
    outline = root.get("outline_evidence")
    x0, y0, x1, _ = bar.bbox
    if (
        root["direction"] != (1.0, 0.0) or not sign_contact(root_box, bar.bbox)
        or (outline is not None and outline["vinculum_seqno"] != bar.seqno)
    ):
        return None
    index, child, radical_box = None, [], root_box
    for item in glyphs:
        pos, glyph = item
        if pos == owner:
            continue
        a, b, c, _ = glyph["bbox"]
        if (
            a >= max(root_box[2] - em * _MAX_JOIN_SIDE_OVERLAP_EM, x0 - em * 0.12)
            and c <= x1 + em * 0.12
            and b >= y0
        ):
            child.append(item)
        elif (
            index is None
            and glyph["text"] in "23456789"
            and len(glyph["text"]) == 1
            and glyph["visibility"] == "visible"
            and glyph["direction"] == (1.0, 0.0)
            and 0.35 * em <= glyph["size"] <= 0.65 * em
            and index_position(root_box, bar.bbox, glyph["bbox"])
            and y0 - 0.6 * em <= glyph["origin"][1] <= y0 + 0.7 * em
        ):
            index = item
            radical_box = union(radical_box, glyph["bbox"])
        else:
            return None
    operand = descend(child, [other for other in bars if other != bar])
    if operand is None:
        return None
    if not covers_child(root_box, bar.bbox, operand.bbox):
        return None
    return Radical(
        owner,
        index[0] if index else None,
        index[1]["text"] if index else None,
        bar,
        operand,
        union(radical_box, bar.bbox, operand.bbox),
        outline,
    )
