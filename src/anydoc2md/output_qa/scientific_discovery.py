"""Page-local math proposals and strictly diagnostic compositional parses."""

from dataclasses import dataclass

from anydoc2md.output_qa.scientific_chain import OPERATORS, SLASH, parse_chain
from anydoc2md.output_qa.scientific_discovery_geometry import validate_proposal
from anydoc2md.output_qa.scientific_discovery_runs import CONNECTORS, make_runs
from anydoc2md.output_qa.scientific_fixed_point import quantise_box
from anydoc2md.output_qa.scientific_fraction import MAX_GLYPHS, glyph_collision, intersects, parse_spatial, spatial_bar
from anydoc2md.output_qa.scientific_polynomial import parse_glyphs
from anydoc2md.output_qa.scientific_radical import ROOT, union
from anydoc2md.scientific_budget import ResourceExceeded

MAX_PARTS = 768
MAX_PROPOSAL_GLYPHS = 256
_CONDITION_RELATIONS = (OPERATORS.keys() - {"="}) | {SLASH}


@dataclass(frozen=True)
class Piece:
    runs: tuple
    bars: tuple
    box: tuple

    @property
    def seeded(self):
        return bool(self.bars) or any(run.seeded for run in self.runs)


def _center(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def _inside(box, masks):
    x, y = _center(box)
    return any(a <= x <= c and b <= y <= d for a, b, c, d in masks)


def _combine(pieces, keys, *, bar=None):
    keys = tuple(sorted(set(keys)))
    if not keys:
        return
    parts = [pieces.pop(key) for key in keys]
    boxes = [part.box for part in parts] + ([bar.ink] if bar else [])
    pieces[keys[0]] = Piece(
        tuple(run for part in parts for run in part.runs),
        tuple(rule for part in parts for rule in part.bars) + ((bar,) if bar else ()),
        union(*boxes),
    )


def _stack(pieces, bar):
    x0, y0, x1, y1 = bar.ink
    up, down = [], []
    for key, part in pieces.items():
        a, b, c, d = part.box
        em = max(g["size"] for r in part.runs for g in r.glyphs)
        if a < x0 - .24 * em or c > x1 + .24 * em or c <= x0 or a >= x1:
            continue
        if 0 < y0 - d <= .95 * em:
            up.append(key)
        elif 0 < b - y1 <= .95 * em:
            down.append(key)
    if up and down:
        _combine(pieces, up + down, bar=bar)


def _attach_fences(pieces):
    fences = [
        (key, part.runs[0].glyphs[0]) for key, part in pieces.items()
        if len(part.runs) == 1 and part.runs[0].text in "()[]{}" and len(part.runs[0].glyphs) == 1
    ]
    for key, glyph in fences:
        if key not in pieces:
            continue
        x0, y0, x1, y1 = glyph["bbox"]
        em = glyph["size"]
        opening = glyph["text"] in "([{"
        hits = [
            i for i, p in pieces.items() if i != key and p.seeded
            and -.06 * em <= (p.box[0] - x1 if opening else x0 - p.box[2]) <= .22 * em
            and max(p.box[1], y0) < min(p.box[3], y1)
        ]
        if len(hits) == 1:
            _combine(pieces, [key, hits[0]])
    # A close/open juxtaposition tight enough to belong to one display.
    for key in tuple(pieces):
        if key not in pieces:
            continue
        part = pieces[key]
        last = max((g for r in part.runs for g in r.glyphs), key=lambda g: g["origin"][0])
        if last["text"] not in ")]}" or not part.seeded:
            continue
        em = last["size"]
        hits = []
        for i, other in pieces.items():
            if i == key or not other.seeded or not 0 <= other.box[0] - part.box[2] <= .22 * em:
                continue
            first = min((g for r in other.runs for g in r.glyphs), key=lambda g: g["origin"][0])
            if first["text"] in "([{" and _same_factor_line(last, first, part, other):
                hits.append(i)
        if len(hits) == 1:
            _combine(pieces, [key, hits[0]])


def _same_factor_line(close, opening, left, right):
    em = close["size"]
    if abs(close["origin"][1] - opening["origin"][1]) <= .26 * em:
        return True
    # Use the rightmost letter of the left piece and leftmost letter of
    # the right piece as a baseline hint. They need not touch the fences.
    bodies = [
        sorted((g for r in piece.runs for g in r.glyphs if g["text"].isalpha()), key=lambda g: g["origin"][0])
        for piece in (left, right)
    ]
    a, b = close["bbox"], opening["bbox"]
    return (
        abs(close["origin"][1] - opening["origin"][1]) <= .85 * em
        and max(a[1], b[1]) < min(a[3], b[3])
        and all(bodies)
        and abs(bodies[0][-1]["origin"][1] - bodies[1][0]["origin"][1]) <= .17 * em
    )


def _radical(pieces, bar):
    owners = [
        (key, g) for key, part in pieces.items() for run in part.runs for g in run.glyphs
        if g.get("outline_evidence", {}).get("vinculum_seqno") == bar.seqno
    ]
    if len(owners) != 1:
        return False
    key, root = owners[0]
    x0, y0, x1, _ = bar.bbox
    em = root["size"]
    children = [
        i for i, part in pieces.items() if i != key
        and x0 - .18 * em <= part.box[0] < x1
        and part.box[2] <= x1 + .24 * em
        and y0 <= part.box[1] <= y0 + em
    ]
    _combine(pieces, [key, *children], bar=bar)
    return True


def _under_vinculum(candidate, vinculum, em):
    x0, y, x1, _ = vinculum.bbox
    a, b, c, _ = candidate.bbox
    margin = .24 * em
    return y < b <= y + 5 * em and x0 - margin <= a < c <= x1 + margin


def _inside_first(bars, runs):
    roots = {
        g["outline_evidence"]["vinculum_seqno"]: g["size"]
        for run in runs for g in run.glyphs if "outline_evidence" in g
    }
    pending = sorted(bars, key=lambda b: (b.bbox[2] - b.bbox[0], -b.bbox[1], b.bbox[0], b.seqno))
    vincula = [bar for bar in pending if bar.seqno in roots]
    # A dependency is strictly lower on the page, so at least one bar is
    # always ready. Count once and update in place to avoid rescanning pairs.
    blocked = {
        bar.seqno: sum(_under_vinculum(other, bar, roots[bar.seqno]) for other in pending)
        for bar in vincula
    }
    while pending:
        i = next(i for i, bar in enumerate(pending) if not blocked.get(bar.seqno))
        ready = pending.pop(i)
        yield ready
        for bar in vincula:
            if blocked[bar.seqno] and _under_vinculum(ready, bar, roots[bar.seqno]):
                blocked[bar.seqno] -= 1


def _adjacent(pieces, owner, glyph, *, left):
    mark = glyph["bbox"]
    _, y = _center(mark)
    em = glyph["size"]
    possible = []
    for key, part in pieces.items():
        if key == owner or not part.seeded or part.box[1] > y or part.box[3] < y:
            continue
        gap = mark[0] - part.box[2] if left else part.box[0] - mark[2]
        if -.08 * em <= gap <= .86 * em:
            possible.append((gap, key))
    possible.sort()
    return (
        possible[0][1] if possible and (
            len(possible) == 1 or possible[1][0] - possible[0][0] >= .18 * em
        ) else None
    )


def _connect(pieces):
    # An interior glyph cannot become a connector at the edge of a
    # component later: joins only enlarge the component.
    anchors = [
        g for part in pieces.values() for r in part.runs
        for g in ((r.glyphs[0], r.glyphs[-1]) if len(r.glyphs) > 1 else r.glyphs)
        if g["text"] in CONNECTORS
    ]
    for glyph in anchors:
        owner = next(k for k, p in pieces.items() if any(glyph is g for r in p.runs for g in r.glyphs))
        current = pieces[owner].box
        eps = glyph["size"] * .12
        left = _adjacent(pieces, owner, glyph, left=True) if glyph["bbox"][0] <= current[0] + eps else None
        right = _adjacent(pieces, owner, glyph, left=False) if glyph["bbox"][2] >= current[2] - eps else None
        # An isolated operator only joins when both operands exist.
        if (left is None or right is None) and not (
            glyph["text"] == "=" and left is None and right is not None and pieces[right].bars
        ) and (
            current[0] >= glyph["bbox"][0] - eps and current[2] <= glyph["bbox"][2] + eps
        ):
            continue
        _combine(pieces, [owner, *(k for k in (left, right) if k is not None)])


def _continuations(pieces):
    lower = [
        (key, part.runs[0].glyphs[0]) for key, part in pieces.items()
        if len(part.runs) == 1 and part.runs[0].text.startswith("=") and len(part.runs[0].glyphs) > 1
    ]
    for key, mark in sorted(lower, key=lambda row: row[1]["origin"][1]):
        if key not in pieces:
            continue
        em = mark["size"]
        lead = pieces[key]
        hits = [
            other for other, part in pieces.items() if other != key
            and .04 * em < lead.box[1] - part.box[3] < 2.5 * em
            and any(g["text"] == "=" and abs(g["origin"][0] - mark["origin"][0]) <= .15 * em
                    for r in part.runs for g in r.glyphs)
        ]
        if len(hits) == 1:
            _combine(pieces, [key, hits[0]])


def _qualifiers(pieces):
    candidates = [
        key for key, part in pieces.items() if len(part.runs) == 1
        and part.runs[0].text.startswith("(") and part.runs[0].text.endswith(")")
        and any(c in _CONDITION_RELATIONS for c in part.runs[0].text)
    ]
    for key in candidates:
        if key not in pieces:
            continue
        part = pieces[key]
        opening = part.runs[0].glyphs[0]
        em, y = opening["size"], opening["origin"][1]
        hits = [
            i for i, p in pieces.items() if i != key and p.seeded
            and em <= part.box[0] - p.box[2] <= 6 * em
            and p.box[1] <= y <= p.box[3]
            and any("=" in r.text or r.seeded for r in p.runs)
            and not any(r.inline for r in p.runs)
        ]
        if len(hits) == 1:
            _combine(pieces, [key, hits[0]])


def _model(glyphs, geometry, box, *, textual):
    if (
        len(glyphs) > MAX_GLYPHS or textual or geometry["rotation"]
        or any(intersects(box, paint) for _, paint in geometry["visual_paint"])
    ):
        return None
    if any(g["text"] == "∴" for g in glyphs):
        return _conclusion(glyphs, geometry, box)
    if any(g["text"] in "=<>≤≥≠" for g in glyphs):
        chain = parse_chain(glyphs, geometry, box)
        if chain is not None:
            return chain.latex
    first = min((n for g in glyphs for n in g["paint_seqnos"]), default=-1)
    if any(intersects(box, p["bbox"]) and not _panel(p, box, first) for p in geometry["drawings"]):
        spatial = parse_spatial(glyphs, geometry, box)
        return spatial.latex if spatial else None
    if any(g["text"] == ROOT for g in glyphs) or any(
        glyph_collision(a, b) for i, a in enumerate(glyphs) for b in glyphs[i + 1:]
    ):
        return None
    poly = parse_glyphs(sorted(glyphs, key=lambda g: g["origin"][0]))
    return poly.expression[1:-1] if poly else None


def _conclusion(glyphs, geometry, box):
    mark, *body = sorted(glyphs, key=lambda g: g["bbox"][0])
    if (
        mark["text"] != "∴" or mark["visibility"] != "visible" or not body
        or any(g["text"] == "∴" or g["bbox"][0] < mark["bbox"][2] for g in body)
        or any(abs(g["origin"][1] - mark["origin"][1]) > .17 * mark["size"] for g in body)
    ):
        return None
    chain = parse_chain(body, geometry, box)
    return rf"\therefore {chain.latex}" if chain is not None and not chain.breaks and chain.condition is None else None


def _panel(path, box, first):
    a, b, c, d = path["bbox"]
    return (
        path["type"] == "f" and path["seqno"] < first and len(path["items"]) == 1
        and path["items"][0][0] == "re" and a <= box[0] <= box[2] <= c and b <= box[1] <= box[3] <= d
    )


def discover_regions(geometry, blocks, grids):
    masks = [row["bbox"] for row in grids]
    runs = [run for run in make_runs(blocks) if not _inside(run.bbox, masks)]
    if len(runs) > MAX_PARTS or len(geometry["drawings"]) > MAX_PARTS:
        raise ResourceExceeded("mathematical discovery page complexity limit exceeded")
    pieces = {i: Piece((run,), (), run.bbox) for i, run in enumerate(runs)}
    _attach_fences(pieces)
    bars = [
        bar for path in geometry["drawings"]
        if (bar := spatial_bar(path)) is not None and not _inside(bar.bbox, masks)
    ]
    for bar in _inside_first(bars, runs):
        if not _radical(pieces, bar):
            _stack(pieces, bar)
    _connect(pieces)
    _continuations(pieces)
    _qualifiers(pieces)
    ordered = sorted((p for p in pieces.values() if p.seeded), key=lambda p: (p.box[1], p.box[0]))
    source = [g for b in blocks for g in b["glyphs"] if g["visibility"] != "invisible"]
    return [_proposal(geometry, part, i, ordered, source) for i, part in enumerate(ordered)]


def _omitted_glyphs(part, glyphs, source):
    owned = {tuple(g["id"]) for g in glyphs}
    x0, y0, x1, y1 = part.box
    for g in source:
        if tuple(g["id"]) in owned:
            continue
        a, b, c, d = g["bbox"]
        x, y = _center((a, b, c, d))
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False


def _proposal(geometry, part, index, proposals, source):
    glyphs = sorted((g for run in part.runs for g in run.glyphs), key=lambda g: g["id"])
    pages = geometry["page"]
    validate_proposal(pages, part.box, glyphs, part.bars)
    oversized = len(glyphs) > MAX_PROPOSAL_GLYPHS
    competing = any(
        other is not part
        and min(part.box[2], other.box[2]) > max(part.box[0], other.box[0])
        and min(part.box[3], other.box[3]) > max(part.box[1], other.box[1])
        for other in proposals
    )
    interleaved = not oversized and not competing and _omitted_glyphs(part, glyphs, source)
    reason = (
        "proposal_glyph_limit" if oversized else "competing_math_regions" if competing
        else "interleaved_source_glyphs" if interleaved else None
    )
    expression = None if reason else _model(
        glyphs, geometry, part.box, textual=any(r.textual for r in part.runs),
    )
    return {
        "id": f"p{pages}/math{index}", "page": pages, "bbox": part.box,
        "status": "NOT VERIFIED",
        "reasons": ["reference_free_math_candidate"] + ([reason] if reason else []),
        "proposal": {
            "layout": "inline" if any(r.inline for r in part.runs) else "display",
            "glyph_count": len(glyphs),
            "glyph_ranges": [] if oversized else [g["output_range"] for g in glyphs],
            # Receipt boundary: compact outward centipoints; grouping above used floats.
            "box_cpt": quantise_box(part.box),
            "glyph_bounds_cpt": [] if oversized else [quantise_box(g["bbox"]) for g in glyphs],
            "rule_ids": [f"p{pages}/draw{n}" for n in sorted(bar.seqno for bar in part.bars)],
            "parse_status": "parsed_unverified" if expression is not None else "abstained",
            "expression": f"${expression}$" if expression is not None else None,
        },
    }
