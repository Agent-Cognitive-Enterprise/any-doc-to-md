"""Annotation and ownership checks for relation sequences."""

from anydoc2md.output_qa.scientific_chain import (
    MAX_RELATIONS,
    OPERATORS,
    SLASH,
    render_sequence,
    split_overlay,
)
from anydoc2md.output_qa.scientific_chain_layout import Mark, condition_edges, row_split
from anydoc2md.output_qa.scientific_radical import union

CONTRACT = "scientific-chain-reconstruction-2"
REFERENCE = "scientific-chain-reference-1"
_KEYS = {"kind", "operands", "relations", "breaks", "condition"}


def _layout(row, *, observed):
    if (
        not isinstance(row, dict) or row.keys() != (_KEYS | {"fences"} if observed else _KEYS)
        or row["kind"] != "chain" or not isinstance(row["operands"], list)
        or not isinstance(row["relations"], list)
        or not 1 <= len(row["relations"]) <= MAX_RELATIONS
        or len(row["operands"]) != len(row["relations"]) + 1
        or not isinstance(row["breaks"], (list, tuple)) or len(row["breaks"]) > 1
        or any(type(n) is not int or not 0 < n < len(row["relations"]) for n in row["breaks"])
    ):
        return False
    return True


def annotated_chain(row, depth, child, *, condition=False):
    return (
        _layout(row, observed=False)
        and (not condition or (row["condition"] is None and not row["breaks"] and len(row["relations"]) == 1))
        and all(isinstance(s, str) and s in OPERATORS for s in row["relations"])
        and all(child(node, depth) for node in row["operands"])
        and (row["condition"] is None or annotated_chain(row["condition"], depth, child, condition=True))
    )


def agrees_chain(node, authored, matches):
    return (
        list(node["breaks"]) == authored["breaks"]
        and [op["symbol"] for op in node["relations"]] == authored["relations"]
        and len(node["operands"]) == len(authored["operands"])
        and all(matches(a, b) for a, b in zip(node["operands"], authored["operands"], strict=True))
        and (
            node["condition"] is None if authored["condition"] is None
            else node["condition"] is not None and agrees_chain(node["condition"], authored["condition"], matches)
        )
    )


def read_marks(bounds, layout):
    if not isinstance(layout, list) or len(layout) != len(bounds) or any(
        not isinstance(row, (list, tuple)) or len(row) != 3
        or not all(type(n) in (float, int) and abs(n) <= 1e7 for n in row)
        or row[2] <= 0
        for row in layout
    ):
        raise ValueError("Invalid chain glyph layout claims")
    return [Mark(tuple(box), (x, y), em) for box, (x, y, em) in zip(bounds, layout, strict=True)]


def _claim(own, index, char, role):
    try:
        return own(index, char)
    except ValueError:
        raise ValueError(f"Invalid or reused {role} glyph") from None


def _own_relation(row, own, marks):
    if (
        not isinstance(row, dict) or row.keys() != {"symbol", "glyphs", "anchor"}
        or not isinstance(row["symbol"], str) or row["symbol"] not in OPERATORS
        or not isinstance(row["glyphs"], (tuple, list))
        or any(type(i) is not int for i in row["glyphs"])
        or type(row["anchor"]) is not int or row["anchor"] not in row["glyphs"]
    ):
        raise ValueError("Invalid relation ownership")
    glyphs, symbol, anchor = row["glyphs"], row["symbol"], row["anchor"]
    if len(glyphs) == 1:
        _claim(own, anchor, symbol, "relation")
    elif len(glyphs) == 2 and symbol == "≠" and glyphs[0] + 1 == glyphs[1]:
        slash = next(i for i in glyphs if i != anchor)
        _claim(own, anchor, "=", "relation")
        _claim(own, slash, SLASH, "relation")
        if not split_overlay(marks[anchor], marks[slash]):
            raise ValueError("Detached composite relation glyphs")
    else:
        raise ValueError("Invalid composite relation ownership")
    return marks[anchor]


def _validate_rows(parts, anchors, breaks):
    upper, lower, cut = row_split(anchors)
    if list(breaks) != ([len(upper)] if lower else []) or upper != tuple(range(len(upper))):
        raise ValueError("Invalid continuation order")
    if lower and (
        any(box[3] >= cut for _, box, _ in parts[:-1]) or parts[-1][1][1] < cut
    ):
        raise ValueError("Overlapping rows")
    for i, mark in enumerate(anchors):
        left, right = parts[i][1], parts[i + 1][1]
        if right[0] < mark.box[2] or (i not in breaks and left[2] > mark.box[0]):
            raise ValueError("Overlapping expression sequence")
        if i and i not in breaks and anchors[i - 1].box[2] >= mark.box[0]:
            raise ValueError("Ambiguous relation order")
    for i, (_, box, _) in enumerate(parts):
        y0, y1 = anchors[min(i, len(anchors) - 1) if i not in breaks else i - 1].box[1::2]
        if not box[1] < (y0 + y1) / 2 < box[3]:
            raise ValueError("Unattached operand")


def read_chain(row, read_child, own, marks, *, condition=False):
    if not _layout(row, observed=True) or (
        condition and (row["condition"] is not None or row["breaks"] or len(row["relations"]) != 1)
    ):
        raise ValueError("Invalid expression sequence")
    parts = [read_child(node) for node in row["operands"]]
    anchors = [_own_relation(op, own, marks) for op in row["relations"]]
    _validate_rows(parts, anchors, row["breaks"])
    qualifier = None
    extents = [box for _, box, _ in parts] + [mark.box for mark in anchors]
    owned = {i for _, _, indexes in parts for i in indexes}
    owned.update(i for op in row["relations"] for i in op["glyphs"])
    fences = row["fences"]
    if not isinstance(fences, (list, tuple)):
        raise ValueError("Invalid qualifier fences")
    if row["condition"] is not None:
        if len(fences) != 2:
            raise ValueError("Missing qualifier fences")
        qualifier, bound, inner = read_chain(row["condition"], read_child, own, marks, condition=True)
        left = _claim(own, fences[0], "(", "qualifier fence")
        right = _claim(own, fences[1], ")", "qualifier fence")
        condition_edges(
            marks[fences[0]], marks[fences[1]], [marks[i] for i in inner],
            [marks[i] for i in owned], anchors,
        )
        extents.extend((left, bound, right))
        owned.update((*fences, *inner))
    elif fences:
        raise ValueError("Unowned qualifier fences")
    return render_sequence(
        [text for text, _, _ in parts], [op["symbol"] for op in row["relations"]], qualifier,
    ), union(*extents), owned
