"""Page-local scientific source evidence, captured before text flattening."""

import hashlib
import re
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

import fitz

from anydoc2md.format_converters._pdf_glyph_outlines import capture_radicals
from anydoc2md.format_converters._pdf_paint import VISUAL_PAINT
from anydoc2md.format_converters._pdf_visibility import attach_paint, contains
from anydoc2md.scientific_budget import ResourceExceeded, ScientificBudget

GEOMETRY_CONTRACT = "scientific-pdf-geometry-2"
# ASCII +/- count as spaced operators ("x + 1"), an unspaced plus ("a+b")
# or signs before a digit ("-6", "-.5", "10^-6"). An unspaced hyphen
# between word characters is hyphenation, so "well-known", ISO dates and
# "COVID-19" stay unflagged.
_EXPRESSION = re.compile(
    r"[=≤≥≠≈×÷±√∛∑∫⁰¹²³⁴⁵⁶⁷⁸⁹₀-₉−⁄]|\w/\w|\w\s[+\-]\s\w|\w\+\w"
    r"|(?<![\w.])[+\-]\.?\d"
)
_ASCII_MATH = re.compile(
    r"(?<![\w.-])(?:\d+[A-Za-z]-\d+[A-Za-z]|[A-Za-z]\^[+-]?\d+|[A-Za-z]\*[A-Za-z])(?![\w.-])"
)


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@dataclass(frozen=True)
class GeometrySelection:
    certify_prefix: bool = False
    page_numbers: Collection[int] | None = None
    outline_pages: Collection[int] | None = ()


def iter_geometry(
    source: Path,
    digest: str | None = None,
    budget: ScientificBudget | None = None,
    *,
    selection: GeometrySelection = GeometrySelection(),
):
    """Yield one page of raw glyphs and paint evidence in PDF extraction order."""
    digest = digest or file_sha256(source)
    with fitz.open(source) as document:
        if budget and len(document) > budget.pages:
            raise ResourceExceeded("scientific page limit exceeded")
        numbers = (
            range(1, len(document) + 1) if selection.page_numbers is None
            else sorted(selection.page_numbers)
        )
        for number in numbers:
            if 1 <= number <= len(document):
                yield _capture(document[number - 1], number, digest, budget, selection)


def _capture(page, number, digest, budget, selection=GeometrySelection()) -> dict:
    raw = page.get_text(
        "rawdict", flags=fitz.TEXTFLAGS_RAWDICT & ~fitz.TEXT_PRESERVE_IMAGES
    )
    blocks = [block for block in raw["blocks"] if block["type"] == 0]
    # Glyph IDs are positions in the nested arrays: (page, block, line, span, char).
    # seqno names the originating paint operation, not a semantic relationship.
    raw_drawings = page.get_drawings(extended=True)
    log = page.get_bboxlog()
    if budget:
        count = len(log) + sum(1 + len(p.get("items", ())) for p in raw_drawings)
        count += sum(len(s["chars"]) for b in blocks for line in b["lines"] for s in line["spans"])
        if count > budget.page_items:
            raise ResourceExceeded("scientific page complexity limit exceeded")
    clips = [tuple(path["scissor"]) for path in raw_drawings if path["type"] == "clip"]
    traces, visibility = attach_paint(
        page, blocks, log, bool(clips) or _has_unresolved_clip(page),
        certify_prefix=selection.certify_prefix,
    )
    drawings = [
        {
            "seqno": path["seqno"],
            "type": path["type"],
            "bbox": tuple(path["rect"]),
            "width": path.get("width"),
            "items": [_drawing_item(item) for item in path["items"]],
            "bar_paint": (
                (not visibility.uncertain or path["seqno"] < visibility.prefix)
                and contains(visibility.crop, tuple(path["rect"]))
                and _supported_bar_paint(path)
            ),
        }
        for path in raw_drawings if path["type"] in {"f", "s", "fs"}
    ]
    paint = [(kind, bbox) for kind, bbox in log if kind in VISUAL_PAINT]
    if (
        (selection.outline_pages is None or number in selection.outline_pages)
        and not visibility.uncertain
        and not any(path["type"] in {"group", "clip"} for path in raw_drawings)
    ):
        if signs := _outline_signs(blocks):
            _annotate_outlines(signs, capture_radicals(page, log, drawings, traces, budget))
    return {
        "contract": GEOMETRY_CONTRACT,
        "source_sha256": digest,
        "page": number,
        "size": (raw["width"], raw["height"]),
        "rotation": page.rotation,
        "blocks": blocks,
        "drawings": drawings,
        "visual_paint": paint,
        "text_paint": traces,
        "clip_bounds": clips,
        "transformation_matrix": tuple(page.transformation_matrix),
        "adapter_dependency": fitz.VersionBind,
    }


def _outline_signs(blocks):
    return [
        char for block in blocks for line in block["lines"] for span in line["spans"]
        for char in span["chars"] if char["c"] == "\u221a"
        and len(char["paint_seqnos"]) == 1 and char["visibility"] in {"visible", "uncertain"}
    ]


def _annotate_outlines(signs, approved):
    for char in signs:
        key = char["paint_seqnos"][0], *(round(n, 2) for n in char["origin"])
        if key in approved:
            char["outline_bbox"], char["outline_evidence"] = approved[key]


def _supported_bar_paint(path) -> bool:
    # Dark, opaque, single-mode paint only. This is not a background/contrast
    # measurement; the source-render annotation must still identify the bar.
    if path["type"] == "s":
        color = path.get("color")
        opaque = path.get("stroke_opacity") == 1 and path.get("dashes") == "[] 0" and path.get("width", 0) > 0
    elif path["type"] == "f":
        color = path.get("fill")
        opaque = path.get("fill_opacity") == 1
    else:
        return False
    return bool(opaque and color and len(color) in (1, 3) and all(0 <= channel <= 0.15 for channel in color))


def _has_unresolved_clip(page) -> bool:
    # Text clipping modes and Form XObjects may clip without a drawing record.
    # This conservative token gate can also withhold pages containing literal
    # examples of these operators; it does not parse PDF content.
    # A raster XObject has an explicit paint rectangle in the bbox log.
    # Only a Form XObject can hide additional unresolved clipping operators.
    if page.get_xobjects():
        return True
    return bool(re.search(rb"(?<!\S)(?:W\*?|[4-7]\s+Tr)(?!\S)", page.read_contents()))


def _drawing_item(item: tuple) -> list:
    return [
        value
        if isinstance(value, (int, str))
        else [tuple(point) for point in value]
        if isinstance(value, fitz.Quad)
        else tuple(value)
        for value in item
    ]


def block_text(block: dict) -> str:
    return "\n".join(
        "".join(char["c"] for span in line["spans"] for char in span["chars"])
        for line in block["lines"]
    )


def block_risks(block: dict, text: str) -> list[str]:
    reasons = []
    if _EXPRESSION.search(text) or _ASCII_MATH.search(text):
        reasons.append("equation_candidate")
    if any(mark in text for mark in ("√", "∛", "∜")):
        reasons.append("radical_scope_unresolved")
    if any(mark in text for mark in ("≠", "̸", "̷")):
        reasons.append("composite_operator_candidate")
    if any(span["flags"] & 1 for line in block["lines"] for span in line["spans"]):
        reasons.append("raised_glyph_candidate")
    if any(_offset_span(line) for line in block["lines"]):
        reasons.append("shifted_baseline_candidate")
    if any(ch == "\ufffd" or 0xE000 <= ord(ch) <= 0xF8FF for ch in text):
        reasons.append("glyph_mapping_unresolved")
    reasons.extend(
        "glyph_visibility_" + visibility for visibility in sorted({
            ch["visibility"] for line in block["lines"] for span in line["spans"]
            for ch in span["chars"] if not ch["c"].isspace() and ch["visibility"] != "visible"
        })
    )
    return reasons


def _offset_span(line: dict) -> bool:
    if tuple(line["dir"]) != (1.0, 0.0) or len(line["spans"]) < 2:
        return False
    largest = max(line["spans"], key=lambda span: span["size"])
    return any(
        span["size"] < largest["size"] * 0.9
        and abs(span["origin"][1] - largest["origin"][1]) > largest["size"] * 0.15
        for span in line["spans"]
    )
