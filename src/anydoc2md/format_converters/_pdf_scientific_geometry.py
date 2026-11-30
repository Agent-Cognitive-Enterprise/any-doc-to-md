"""Page-local scientific source evidence, captured before text flattening."""

import hashlib
import re
from pathlib import Path

import fitz

from anydoc2md.format_converters._pdf_paint import VISUAL_PAINT

GEOMETRY_CONTRACT = "scientific-pdf-geometry-1"
# ASCII +/- count as spaced operators ("x + 1"), an unspaced plus ("a+b")
# or signs before a digit ("-6", "-.5", "10^-6"). An unspaced hyphen
# between word characters is hyphenation, so "well-known", ISO dates and
# "COVID-19" stay unflagged.
_EXPRESSION = re.compile(
    r"[=≤≥≠≈×÷±√∛∑∫⁰¹²³⁴⁵⁶⁷⁸⁹₀-₉−⁄]|\w/\w|\w\s[+\-]\s\w|\w\+\w"
    r"|(?<![\w.])[+\-]\.?\d"
)


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def iter_geometry(source: Path, digest: str | None = None):
    """Yield one page of raw glyphs and paint evidence in PDF extraction order."""
    digest = digest or file_sha256(source)
    with fitz.open(source) as document:
        for number, page in enumerate(document, 1):
            yield _capture(page, number, digest)


def _capture(page, number: int, digest: str) -> dict:
    raw = page.get_text(
        "rawdict", flags=fitz.TEXTFLAGS_RAWDICT & ~fitz.TEXT_PRESERVE_IMAGES
    )
    blocks = [block for block in raw["blocks"] if block["type"] == 0]
    # Glyph IDs are positions in the nested arrays: (page, block, line, span, char).
    # seqno names the originating paint operation, not a semantic relationship.
    drawings = [
        {
            "seqno": path["seqno"],
            "type": path["type"],
            "bbox": tuple(path["rect"]),
            "width": path.get("width"),
            "items": [_drawing_item(item) for item in path["items"]],
        }
        for path in page.get_drawings()
    ]
    paint = [(kind, bbox) for kind, bbox in page.get_bboxlog() if kind in VISUAL_PAINT]
    return {
        "contract": GEOMETRY_CONTRACT,
        "source_sha256": digest,
        "page": number,
        "size": (raw["width"], raw["height"]),
        "rotation": page.rotation,
        "blocks": blocks,
        "drawings": drawings,
        "visual_paint": paint,
        "adapter_dependency": fitz.VersionBind,
    }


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
    if _EXPRESSION.search(text):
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
