"""Bounded spatial parser for independently witnessed stacked fractions."""

from dataclasses import dataclass
from math import isfinite
from statistics import median

from anydoc2md.output_qa.scientific_polynomial import Polynomial, compose, parse_glyphs

MAX_GLYPHS = 80
MAX_DEPTH = 3
MAX_BARS = 2**MAX_DEPTH - 1
MAX_WITNESSES = 64
Box = tuple[float, float, float, float]


def valid_box(value) -> bool:
    return (
        isinstance(value, (list, tuple))
        and len(value) == 4
        and all(
            type(n) in (int, float) and abs(n) <= 1e7 and isfinite(n) for n in value
        )
        and value[0] < value[2]
        and value[1] <= value[3]
    )


def encloses(outer, inner) -> bool:
    return (
        outer[0] <= inner[0] <= inner[2] <= outer[2]
        and outer[1] <= inner[1] <= inner[3] <= outer[3]
    )


def intersects(a, b) -> bool:
    return max(a[0], b[0]) <= min(a[2], b[2]) and max(a[1], b[1]) <= min(a[3], b[3])


def _union(*boxes):
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


@dataclass(frozen=True)
class Bar:
    seqno: int
    bbox: Box
    ink: Box


@dataclass(frozen=True)
class GlyphRun:
    polynomial: Polynomial
    glyphs: tuple[int, ...]
    bbox: Box

    @property
    def latex(self) -> str:
        return self.polynomial.expression[1:-1]

    def evidence(self) -> dict:
        return {
            "kind": "glyph_run",
            "tokens": self.polynomial.tokens,
            "glyphs": self.glyphs,
            "bbox": self.bbox,
        }


@dataclass(frozen=True)
class Fraction:
    bar: Bar
    numerator: "GlyphRun | Fraction"
    denominator: "GlyphRun | Fraction"

    @property
    def bbox(self) -> Box:
        return _union(self.bar.ink, self.numerator.bbox, self.denominator.bbox)

    @property
    def latex(self) -> str:
        return r"\frac{" + self.numerator.latex + "}{" + self.denominator.latex + "}"

    def evidence(self) -> dict:
        return {
            "kind": "fraction",
            "bar": {"seqno": self.bar.seqno, "bbox": self.bar.bbox},
            "numerator": self.numerator.evidence(),
            "denominator": self.denominator.evidence(),
        }


class _AmbiguousFraction(ValueError):
    pass


def _bar(path) -> Bar | None:
    box = tuple(path["bbox"])
    if not valid_box(box) or not path["bar_paint"] or len(path["items"]) != 1:
        return None
    width, height = box[2] - box[0], box[3] - box[1]
    item = path["items"][0][0]
    if item == "l" and path["type"] == "s" and height <= 0.2:
        thickness = path["width"]
        pad = thickness / 2
    elif item == "re" and path["type"] == "f":
        thickness, pad = height, 0
    else:
        return None
    if not 0 < thickness <= min(1.5, width / 10) or width < 3:
        return None
    x0, y0, x1, y1 = box
    return Bar(path["seqno"], box, (x0 - pad, y0 - pad, x1 + pad, y1 + pad))


def parse_fraction(glyphs, geometry, region) -> Fraction | None:
    """Search for a unique complete tree; the annotation never selects the bar or operands."""
    if not 2 <= len(glyphs) <= MAX_GLYPHS or any(
        g["visibility"] != "visible"
        or not valid_box(g["bbox"])
        or not encloses(region, g["bbox"])
        for g in glyphs
    ):
        return None
    if any(intersects(region, box) for _, box in geometry["visual_paint"]):
        return None
    if any(
        _glyph_collision(a, b) for i, a in enumerate(glyphs) for b in glyphs[i + 1 :]
    ):
        return None
    bars = []
    for path in geometry["drawings"]:
        if intersects(region, path["bbox"]):
            bar = _bar(path)
            if bar is None or not encloses(region, bar.ink) or len(bars) == MAX_BARS:
                return None
            bars.append(bar)
    if not bars or len({bar.seqno for bar in bars}) != len(bars):
        return None
    if any(intersects(a.ink, b.ink) for i, a in enumerate(bars) for b in bars[i + 1 :]):
        return None
    try:
        parsed = _parse(list(enumerate(glyphs)), bars, MAX_DEPTH)
    except _AmbiguousFraction:
        return None
    return parsed if isinstance(parsed, Fraction) else None


def _glyph_collision(a, b):
    x, y = a["bbox"], b["bbox"]
    threshold = min(a["size"], b["size"]) * 0.12
    return (
        min(x[2], y[2]) - max(x[0], y[0]) > threshold
        and min(x[3], y[3]) - max(x[1], y[1]) > threshold
    )


def _parse(glyphs, bars, depth):
    if not glyphs:
        return None
    if not bars:
        ordered = sorted(glyphs, key=lambda item: item[1]["origin"][0])
        polynomial = parse_glyphs([glyph for _, glyph in ordered])
        if polynomial is None or "=" in polynomial.tokens:
            return None
        return GlyphRun(
            polynomial,
            tuple(index for index, _ in ordered),
            _union(*(glyph["bbox"] for _, glyph in ordered)),
        )
    if not depth or len(glyphs) < len(bars) + 1:
        return None
    found = None
    for bar in bars:
        result = _split(glyphs, bars, bar, depth)
        if result is not None:
            if found is not None:
                raise _AmbiguousFraction
            found = result
    return found


def _split(glyphs, bars, bar, depth):
    up = [item for item in glyphs if item[1]["bbox"][3] < bar.ink[1]]
    down = [item for item in glyphs if item[1]["bbox"][1] > bar.ink[3]]
    if not up or not down or len(up) + len(down) != len(glyphs):
        return None
    above = [other for other in bars if other.ink[3] < bar.ink[1]]
    below = [other for other in bars if other.ink[1] > bar.ink[3]]
    if len(above) + len(below) + 1 != len(bars):
        return None
    # A nested bar must fit visibly inside its parent. Equal-width rules
    # cannot by themselves identify which of two divisions owns the other.
    if any(
        other.ink[0] <= bar.ink[0]
        or other.ink[2] >= bar.ink[2]
        or other.ink[2] - other.ink[0] > 0.85 * (bar.ink[2] - bar.ink[0])
        for other in (*above, *below)
    ):
        return None
    numerator, denominator = (
        _parse(up, above, depth - 1),
        _parse(down, below, depth - 1),
    )
    if numerator is None or denominator is None:
        return None
    em = median(item[1]["size"] for item in glyphs)
    if not _attached(bar, numerator.bbox, denominator.bbox, em):
        return None
    return Fraction(bar, numerator, denominator)


def _attached(bar, top, bottom, em):
    x0, y0, x1, y1 = bar.ink
    width = x1 - x0
    widest = max(top[2] - top[0], bottom[2] - bottom[0])
    return (
        0 < y0 - top[3] <= em * 0.9
        and 0 < bottom[1] - y1 <= em * 0.9
        and width <= widest + max(em * 0.65, widest * 0.3)
        and all(
            x0 - em * 0.2 <= box[0] <= box[2] <= x1 + em * 0.2
            and abs((box[0] + box[2]) - (x1 + x0)) <= max(em * 0.7, width * 0.35)
            for box in (top, bottom)
        )
    )


def operand_polynomial(tokens) -> Polynomial | None:
    if not isinstance(tokens, (list, tuple)) or not all(
        isinstance(t, str) for t in tokens
    ):
        return None
    parsed = compose(tuple(tokens))
    return parsed if parsed and "=" not in parsed.tokens else None
