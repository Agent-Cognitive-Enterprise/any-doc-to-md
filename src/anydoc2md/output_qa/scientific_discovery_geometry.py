"""Guard discovery's native geometry before grouping or quantising it."""

from anydoc2md.output_qa.scientific_fixed_point import MAX_ABS_POINTS
from anydoc2md.output_qa.scientific_fraction import encloses, valid_box


def _number(value):
    return type(value) in (int, float) and abs(value) <= MAX_ABS_POINTS


def _pair(value):
    return isinstance(value, (list, tuple)) and len(value) == 2 and all(map(_number, value))


def _box(value):
    # Combining glyphs and vector centerlines may have a zero-width/height box.
    return (
        isinstance(value, (list, tuple)) and len(value) == 4
        and all(map(_number, value))
        and value[0] <= value[2] and value[1] <= value[3]
    )


def validate_page(geometry, blocks):
    page = geometry["page"]
    for block in blocks:
        if not _box(block["bbox"]):
            raise ValueError(f"Malformed discovery geometry on page {page}: block bounds")
        for glyph in block["glyphs"]:
            if (
                not _box(glyph["bbox"]) or not _pair(glyph["origin"]) or not _pair(glyph["direction"])
                or not _number(glyph["size"]) or glyph["size"] <= 0
                or ("outline_bbox" in glyph and not _box(glyph["outline_bbox"]))
            ):
                raise ValueError(f"Malformed discovery geometry on page {page}: glyph")
    for path in geometry["drawings"]:
        if not _box(path["bbox"]) or (path["bar_paint"] and path["type"] == "s" and not _number(path["width"])):
            raise ValueError(f"Malformed discovery geometry on page {page}: drawing")
    if any(not _box(box) for _, box in geometry["visual_paint"]):
        raise ValueError(f"Malformed discovery geometry on page {page}: visual paint bounds")


def validate_proposal(page, box, glyphs, bars):
    """Outward quantisation must not hide a point-space ownership error."""
    if (
        not valid_box(box)
        or any(not _box(g["bbox"]) or not encloses(box, g["bbox"]) for g in glyphs)
        or any(not _box(bar.ink) or not encloses(box, bar.ink) for bar in bars)
    ):
        raise ValueError(f"Malformed discovery geometry on page {page}: proposal containment")
