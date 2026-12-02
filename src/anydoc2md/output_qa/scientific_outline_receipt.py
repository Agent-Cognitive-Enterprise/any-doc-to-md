"""Validate the shape and internal geometry of a native outline claim."""

import re

_DIGESTS = ("font_sha256", "contour_sha256")
_INTEGERS = ("font_xref", "glyph_id", "paint_seqno", "vinculum_seqno")
_FIELDS = {*_DIGESTS, *_INTEGERS, "contact", "transform", "stroke_width"}


def _vector(value, length):
    return isinstance(value, (list, tuple)) and len(value) == length


def valid_outline_claim(value, seq, bar, sign):
    """Does not authenticate the claim against the PDF; replay does read it."""
    if not isinstance(value, dict) or value.keys() != _FIELDS:
        return False
    if not all(type(value[k]) is int and value[k] >= 0 for k in _INTEGERS):
        return False
    if not all(
        isinstance(value[k], str) and re.fullmatch(r"[0-9a-f]{64}", value[k])
        for k in _DIGESTS
    ):
        return False
    point, matrix, width = value["contact"], value["transform"], value["stroke_width"]
    if not _vector(point, 2) or not _vector(matrix, 6):
        return False
    if not all(type(n) in (float, int) and abs(n) < 1e6 for n in (*point, *matrix, width)):
        return False
    x, y = point
    return (
        0.08 <= width <= 1.5 and value["paint_seqno"] < seq == value["vinculum_seqno"]
        and bar[0] < x < min(bar[2], bar[0] + width * 1.5)
        and bar[1] - width / 2 < y < bar[1] + width / 2
        and sign[0] - 1e-6 <= x <= sign[2] + 1e-6
        and sign[1] - 1e-6 <= y <= sign[3] + 1e-6
    )
