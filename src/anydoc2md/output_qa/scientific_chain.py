"""Bounded relation sequences assembled from the existing spatial operands."""

from dataclasses import dataclass, replace

from anydoc2md.output_qa.scientific_chain_layout import Mark, condition_edges, row_split
from anydoc2md.output_qa.scientific_fraction import (
    MAX_BARS,
    MAX_GLYPHS,
    Fraction,
    GlyphRun,
    encloses,
    glyph_collision,
    glyph_run,
    intersects,
    parse_spatial,
    spatial_bar,
    valid_box,
)
from anydoc2md.output_qa.scientific_radical import ROOT

OPERATORS = {"=": "=", "≠": r"\ne", "<": "<", ">": ">", "≤": r"\le", "≥": r"\ge"}
SLASH = "\u0338"
MAX_RELATIONS = 4


@dataclass(frozen=True)
class Relation:
    symbol: str
    glyphs: tuple[int, ...]
    anchor: int

    def evidence(self):
        return {"symbol": self.symbol, "glyphs": self.glyphs, "anchor": self.anchor}


def split_overlay(equals, slash):
    return (
        zero_width_box(slash.box)
        and equals.origin == slash.origin
        and equals.em == slash.em
        and abs(slash.box[0] - equals.box[0]) <= .01
        and max(equals.box[1], slash.box[1]) < min(equals.box[3], slash.box[3])
    )


def zero_width_box(box):
    return (
        isinstance(box, (list, tuple)) and len(box) == 4
        and type(box[0]) in (int, float) and type(box[2]) in (int, float) and box[0] == box[2]
        and valid_box((box[0], box[1], box[2] + 1, box[3]))
    )


@dataclass(frozen=True)
class ExpressionSequence:
    operands: tuple
    relations: tuple[Relation, ...]
    breaks: tuple[int, ...] = ()
    condition: "ExpressionSequence | None" = None
    fences: tuple[int, ...] = ()

    @property
    def latex(self):
        return render_sequence(
            [node.latex for node in self.operands],
            [op.symbol for op in self.relations],
            self.condition.latex if self.condition else None,
        )

    def evidence(self):
        return {
            "kind": "chain",
            "operands": [node.evidence() for node in self.operands],
            "relations": [op.evidence() for op in self.relations],
            "breaks": self.breaks,
            "condition": self.condition.evidence() if self.condition else None,
            "fences": self.fences,
        }


def render_sequence(operands, operators, condition):
    text = operands[0] + "".join(
        f" {OPERATORS[op]} {right}" for op, right in zip(operators, operands[1:], strict=True)
    )
    return text + (rf"\quad ({condition})" if condition is not None else "")


def parse_chain(glyphs, geometry, region):
    if not 3 <= len(glyphs) <= MAX_GLYPHS or any(
        intersects(region, box) for _, box in geometry["visual_paint"]
    ):
        return None
    glyphs = [
        g | {"bbox": g.get("outline_bbox")} if g["text"] == ROOT else g for g in glyphs
    ]
    if len({tuple(g["id"]) for g in glyphs}) != len(glyphs) or any(
        not _eligible(g, region) for g in glyphs
    ):
        return None
    paint = min((s for g in glyphs for s in g["paint_seqnos"]), default=-1)
    paths = [
        path for path in geometry["drawings"]
        if intersects(region, path["bbox"]) and not (
            path["type"] == "f" and path["seqno"] < paint
            and len(path["items"]) == 1 and path["items"][0][0] == "re"
            and encloses(path["bbox"], region)
        )
    ]
    bars = [spatial_bar(path) for path in paths]
    if len(bars) > MAX_BARS or any(bar is None or not encloses(region, bar.ink) for bar in bars):
        return None
    if len({bar.seqno for bar in bars}) != len(bars):
        return None
    try:
        return _Layout(glyphs, paths, bars, region).parse()
    except ValueError:
        return None


def _eligible(glyph, region):
    box, text = glyph["bbox"], glyph["text"]
    return (
        (valid_box(box) or (text == SLASH and zero_width_box(box)))
        and encloses(region, box)
        and glyph["direction"] == (1.0, 0.0)
        and glyph["size"] > 0
        and (glyph["visibility"] == "visible" or (
            glyph["visibility"] == "uncertain" and text == ROOT and glyph.get("outline_evidence")
        ))
    )


class _Layout:
    def __init__(self, glyphs, paths, bars, region):
        self.glyphs = glyphs
        self.paths = paths
        self.bars = bars
        self.region = region
        self.used = set()

    def parse(self):
        glyphs = list(enumerate(self.glyphs))
        relations = self._relations(glyphs)
        if not 1 <= len(relations) <= MAX_RELATIONS:
            return None
        glyphs, relations, condition, fences = self._condition(glyphs, relations)
        if not relations:
            return None
        rows = self._rows(glyphs, relations)
        operands, ops, breaks = [], [], []
        for number, (row, markers, band) in enumerate(rows):
            markers = self._horizontal_order(markers)
            if number:
                breaks.append(len(ops))
            operands.extend(self._partition(row, markers, band, continuation=bool(number)))
            ops.extend(markers)
        if len(self.used) != len(self.bars):
            return None
        return ExpressionSequence(tuple(operands), tuple(ops), tuple(breaks), condition, fences)

    def _relations(self, glyphs):
        relations = []
        consumed = set()
        for i, g in glyphs:
            text = g["text"]
            if text not in OPERATORS:
                continue
            slashes = [
                j for j, other in glyphs if text == "=" and other["text"] == SLASH
                and abs(j - i) == 1 and split_overlay(self._mark(i), self._mark(j))
                and other["paint_seqnos"]
                and other["paint_seqnos"] == g["paint_seqnos"]
            ]
            if slashes:
                if len(slashes) != 1 or slashes[0] in consumed:
                    raise ValueError("Ambiguous relation overlay")
                slash = slashes[0]
                relations.append(Relation("≠", tuple(sorted((slash, i))), i))
                consumed.add(slash)
            else:
                relations.append(Relation(text, (i,), i))
        if any(g["text"] == SLASH and i not in consumed for i, g in glyphs):
            raise ValueError("Unowned relation overlay")
        return relations

    def _mark(self, index):
        return Mark.from_glyph(self.glyphs[index])

    def _horizontal_order(self, relations):
        return sorted(relations, key=lambda relation: self._mark(relation.anchor).origin[0])

    def _condition(self, glyphs, relations):
        # A detached, terminal parenthesized relation on the final baseline
        # is a condition, not a multiplication factor or chain operand.
        ordered = sorted(glyphs, key=lambda pair: pair[1]["origin"][0])
        left = next((n for n in range(len(ordered) - 1, -1, -1)
                     if ordered[n][1]["text"] == "("), 0)
        suffix, prefix = ordered[left:], ordered[:left]
        markers = [r for r in relations if r.anchor in {i for i, _ in suffix}]
        if not markers or not prefix or suffix[0][1]["text"] != "(" or suffix[-1][1]["text"] != ")":
            return glyphs, relations, None, ()
        if len(markers) != 1:
            raise ValueError("Ambiguous qualifier")
        main = [r for r in relations if r not in markers]
        left, right = condition_edges(
            self._mark(suffix[0][0]), self._mark(suffix[-1][0]),
            [self._mark(i) for i, _ in suffix[1:-1]], [self._mark(i) for i, _ in prefix],
            [self._mark(r.anchor) for r in main],
        )
        box = (left, self.region[1], right, self.region[3])
        operands = self._partition(suffix[1:-1], markers, box)
        return prefix, main, ExpressionSequence(
            tuple(operands), tuple(markers)
        ), (suffix[0][0], suffix[-1][0])

    def _rows(self, glyphs, relations):
        upper, lower, cut = row_split([self._mark(r.anchor) for r in relations])
        if cut is None:
            return [(glyphs, relations, self.region)]
        top = [(i, g) for i, g in glyphs if g["bbox"][3] < cut]
        bottom = [(i, g) for i, g in glyphs if g["bbox"][1] >= cut]
        if len(top) + len(bottom) != len(glyphs):
            raise ValueError("Overlapping rows")
        x0, y0, x1, y1 = self.region
        return [(top, [relations[i] for i in upper], (x0, y0, x1, cut)),
                (bottom, [relations[i] for i in lower], (x0, cut, x1, y1))]

    def _partition(self, glyphs, relations, band, *, continuation=False):
        boxes = [self._mark(r.anchor).box for r in relations]
        markers = {i for r in relations for i in r.glyphs}
        if not markers <= {i for i, _ in glyphs} or any(a[2] >= b[0] for a, b in zip(boxes, boxes[1:])):
            raise ValueError("Ambiguous relation order")
        intervals = list(zip([band[0], *(b[2] for b in boxes)], [*(b[0] for b in boxes), band[2]]))
        groups = [
            [(i, g) for i, g in glyphs if i not in markers and a <= g["bbox"][0] <= g["bbox"][2] <= b]
            for a, b in intervals
        ]
        if sum(map(len, groups)) != len(glyphs) - len(markers):
            raise ValueError("Shared or overlapping operand")
        if continuation and groups[0]:
            raise ValueError("Continuation repeats a left operand")
        return [
            self._operand(group, (a, band[1], b, band[3]), boxes[min(j, len(boxes) - 1)])
            for j, ((a, b), group) in enumerate(zip(intervals, groups, strict=True))
            if not continuation or j
        ]

    def _operand(self, group, box, marker):
        selected = [(p, bar) for p, bar in zip(self.paths, self.bars, strict=True) if encloses(box, bar.ink)]
        if not group or any(bar.seqno in self.used for _, bar in selected):
            raise ValueError("Missing or shared operand")
        self.used.update(bar.seqno for _, bar in selected)
        if selected:
            observed = parse_spatial(
                [g for _, g in group], {"drawings": [p for p, _ in selected], "visual_paint": []}, box
            )
            if observed is not None:
                observed = _remap(observed, [i for i, _ in group])
        else:
            if any(glyph_collision(a, b) for j, (_, a) in enumerate(group) for _, b in group[j + 1:]):
                raise ValueError("Overlapping operand glyphs")
            observed = glyph_run(group)
        if observed is None or not observed.bbox[1] < (marker[1] + marker[3]) / 2 < observed.bbox[3]:
            raise ValueError("Unattached operand")
        return observed


def _remap(node, indices):
    if isinstance(node, GlyphRun):
        return replace(node, glyphs=tuple(indices[i] for i in node.glyphs))
    if isinstance(node, Fraction):
        return replace(node, numerator=_remap(node.numerator, indices), denominator=_remap(node.denominator, indices))
    return replace(
        node, sign=indices[node.sign], index=None if node.index is None else indices[node.index],
        radicand=_remap(node.radicand, indices),
    )
