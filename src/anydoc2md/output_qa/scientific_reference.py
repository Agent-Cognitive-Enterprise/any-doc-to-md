"""Independent source-region annotations and strict comparison of mapped output."""

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

from anydoc2md.output_qa.scientific_fraction import MAX_WITNESSES
from anydoc2md.output_qa.scientific_chain import SLASH
from anydoc2md.output_qa.scientific_radical import ROOT
from anydoc2md.output_qa.scientific_fraction_evidence import GLYPH_RANGED, AuthoredSpatial, check_spatial
from anydoc2md.output_qa.scientific_structure import Structure, check_structure, load_structure
from anydoc2md.scientific_budget import ResourceExceeded

REFERENCE_CONTRACT = "scientific-source-reference-1"
MATH_CONTRACT = "scientific-math-latex-1"
_DOLLAR = re.compile(r"(?<!\\)(?:\\\\)*([$]+)")


@dataclass(frozen=True)
class Witness:
    identity: str
    page: int
    bbox: tuple[float, float, float, float]
    expected: str
    evidence_type: str
    annotation: str
    interpretation: str
    qualifiers: tuple[str, ...]
    relationships: tuple[str, ...]
    structure: Structure | AuthoredSpatial | None = None


def load_references(path: Path, source_sha256: str) -> tuple[list[Witness], str]:
    return parse_references(path.read_bytes(), source_sha256)


def read_reference_bytes(path: Path, receipt_bytes: int) -> bytes:
    limit = min(receipt_bytes // 4, 256 * 1024)
    with path.open("rb") as stream:
        content = stream.read(limit + 1)
    if len(content) > limit:
        raise ResourceExceeded(f"Scientific reference byte limit exceeded ({limit} bytes)")
    return content


def parse_references(content: bytes, source_sha256: str) -> tuple[list[Witness], str]:
    data = json.loads(content)
    if not isinstance(data, dict) or data.get("contract") != REFERENCE_CONTRACT:
        raise ValueError("Unsupported scientific reference contract")
    if source_sha256 != data.get("source_sha256"):
        raise ValueError("Scientific reference source digest mismatch")
    if data.get("annotation_version") != 1 or not isinstance(
        data.get("witnesses"), list
    ):
        raise ValueError("Invalid scientific reference annotations")
    witnesses = [_witness(row) for row in data["witnesses"]]
    if not witnesses or len({w.identity for w in witnesses}) != len(witnesses):
        raise ValueError("Scientific witness IDs must be distinct and non-empty")
    fractions = [w for w in witnesses if isinstance(w.structure, AuthoredSpatial)]
    if len(fractions) > MAX_WITNESSES:
        raise ValueError("Scientific spatial witness limit exceeded")
    if any(a.page == b.page and _overlaps(a.bbox, b.bbox)
           for i, a in enumerate(fractions) for b in fractions[i + 1:]):
        raise ValueError("Overlapping spatial witness regions")
    return witnesses, hashlib.sha256(content).hexdigest()


def _witness(row: dict) -> Witness:
    if not isinstance(row, dict):
        raise ValueError("Invalid scientific witness")
    required = ("id", "expected", "annotation", "interpretation")
    if any(
        not isinstance(row.get(field), str) or not row[field].strip()
        for field in required
    ):
        raise ValueError(
            "Scientific witness requires identity, expected text and annotation"
        )
    if row.get("evidence_type") not in ("rendered_source", "authored_structure"):
        raise ValueError("Scientific witness requires independent source evidence")
    representation = row.get("representation", "literal")
    if representation not in ("literal", MATH_CONTRACT):
        raise ValueError("Unsupported scientific witness representation")
    if representation == MATH_CONTRACT and not valid_math_delimiters(row["expected"]):
        raise ValueError("Invalid mathematical delimiters in scientific witness")
    bbox = row.get("bbox")
    if (
        not isinstance(bbox, list)
        or len(bbox) != 4
        or any(type(n) not in (int, float) or not math.isfinite(n) for n in bbox)
        or not (bbox[0] < bbox[2] and bbox[1] < bbox[3])
    ):
        raise ValueError("Invalid scientific witness coordinates")
    if type(row.get("page")) is not int or row["page"] < 1:
        raise ValueError("Invalid scientific witness page")
    for field in ("qualifiers", "relationships"):
        if not isinstance(row.get(field), list) or any(
            not isinstance(item, str) for item in row[field]
        ):
            raise ValueError(f"Invalid scientific witness {field}")
    return Witness(
        row["id"],
        row["page"],
        tuple(bbox),
        row["expected"],
        row["evidence_type"],
        row["annotation"],
        row["interpretation"],
        tuple(row["qualifiers"]),
        tuple(row["relationships"]),
        load_structure(row["structure"]) if "structure" in row else None,
    )


def compare_witness(
    witness: Witness, blocks: list[dict], output: bytes, *, offset: int = 0, geometry=None
) -> dict:
    ranged = isinstance(witness.structure, AuthoredSpatial) and witness.structure.kind in GLYPH_RANGED
    matched = blocks if ranged else [row for row in blocks if _overlaps(witness.bbox, row["bbox"])]
    if ranged:
        matched = [
            row | {"glyphs": glyphs} for row in matched
            if (glyphs := [g for g in row["glyphs"] if _radical_glyph_matches(witness.bbox, g)])
        ]
    ranges = (
        [g["output_range"] for row in matched for g in row["glyphs"]]
        if ranged else [row["output_range"] for row in matched]
    )
    result = {
        "id": witness.identity,
        "page": witness.page,
        "bbox": witness.bbox,
        "evidence_type": witness.evidence_type,
        "output_ranges": ranges,
    }
    if (
        not matched
        or any(row["page"] != witness.page or (
            any(not _contains(witness.bbox, g.get("outline_bbox", g["bbox"])) for g in row["glyphs"] if not _metric_root(g))
            if ranged else not _contains(witness.bbox, row["bbox"])
        ) for row in matched)
        or len({row["id"] for row in matched}) != len(matched)
    ):
        return result | {
            "status": "NOT VERIFIED",
            "reason": "unreliable_output_mapping",
        }
    literal = compare_ranges(witness.expected, ranges, output, offset=offset, separator=b"" if ranged else b"\n\n")
    mapped = literal["status"] != "NOT VERIFIED"
    structural, extra = "NOT VERIFIED", {}
    if mapped and isinstance(witness.structure, AuthoredSpatial):
        structural, reconstruction = check_spatial(witness, matched, geometry, literal["status"])
        extra["reconstruction"] = reconstruction
        if literal["status"] == "PASS" and structural == "NOT VERIFIED":
            extra.update(status="NOT VERIFIED", reason=f"{witness.structure.kind}_structure_unresolved")
    elif mapped and witness.structure:
        structural = check_structure(witness.structure, matched)
    return result | literal | {
        "status": "FAIL" if structural == "FAIL" else literal["status"],
        "reason": "structural_relationship_mismatch" if structural == "FAIL" else literal["reason"],
        "mapping": "PASS" if mapped else "NOT VERIFIED",
        "literal": literal["status"],
        "structural": structural,
    } | extra


def _metric_root(glyph):
    return glyph["text"] == ROOT and "outline_bbox" not in glyph


def _radical_glyph_matches(box, glyph):
    if _metric_root(glyph) or glyph["text"] == SLASH:
        x, y = glyph["origin"]
        return box[0] <= x <= box[2] and box[1] <= y <= box[3]
    return _overlaps(box, glyph.get("outline_bbox", glyph["bbox"]))


def compare_ranges(
    expected: str, ranges: list, output: bytes, *, offset: int = 0, separator: bytes = b"\n\n",
) -> dict:
    slices = _verified_slices(ranges, output, offset)
    if slices is None:
        return {"status": "NOT VERIFIED", "reason": "unreliable_output_mapping"}
    observed = separator.join(slices)
    if observed == expected.encode("utf-8"):
        return {"status": "PASS", "reason": "independent_region_text_match"}
    return {
        "status": "FAIL",
        "reason": "independent_region_text_mismatch",
        "observed_sha256": hashlib.sha256(observed).hexdigest(),
    }


def _verified_slices(ranges: list, output: bytes, offset: int) -> list[bytes] | None:
    if not ranges:
        return None
    previous_end = offset
    slices = []
    for interval in ranges:
        if not isinstance(interval, (tuple, list)) or len(interval) != 2:
            return None
        start, end = interval
        if (
            type(start) is not int or type(end) is not int
            or not previous_end <= start < end <= offset + len(output)
        ):
            return None
        part = output[start - offset : end - offset]
        try:
            part.decode("utf-8")
        except UnicodeDecodeError:
            return None
        slices.append(part)
        previous_end = end
    return slices


def _overlaps(a, b) -> bool:
    return max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])


def _contains(a, b) -> bool:
    return a[0] <= b[0] <= b[2] <= a[2] and a[1] <= b[1] <= b[3] <= a[3]


def valid_math_delimiters(text: str) -> bool:
    """Validate an annotated math fragment, not arbitrary prose or TeX."""
    opened = None
    start = None
    for match in _DOLLAR.finditer(text):
        marker = match[1]
        if marker not in ("$", "$$"):
            return False
        if opened is None:
            opened = marker
            start = match.end(1)
        elif opened == marker:
            if not text[start:match.start(1)].strip():
                return False
            opened = None
        else:
            return False
    return opened is None
