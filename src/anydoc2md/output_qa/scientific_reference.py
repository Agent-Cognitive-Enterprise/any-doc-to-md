"""Independent source-region annotations and strict comparison of mapped output."""

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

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


def load_references(path: Path, source_sha256: str) -> tuple[list[Witness], str]:
    content = path.read_bytes()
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
    )


def compare_witness(
    witness: Witness, blocks: list[dict], output: bytes, *, offset: int = 0
) -> dict:
    matched = [row for row in blocks if _overlaps(witness.bbox, row["bbox"])]
    ranges = [row["output_range"] for row in matched]
    result = {
        "id": witness.identity,
        "page": witness.page,
        "bbox": witness.bbox,
        "evidence_type": witness.evidence_type,
        "output_ranges": ranges,
    }
    if not matched or not all(_contains(witness.bbox, row["bbox"]) for row in matched):
        return result | {
            "status": "NOT VERIFIED",
            "reason": "unreliable_output_mapping",
        }
    return result | compare_ranges(witness.expected, ranges, output, offset=offset)


def compare_ranges(
    expected: str, ranges: list, output: bytes, *, offset: int = 0
) -> dict:
    if not ranges or any(
        not (0 <= start - offset < end - offset <= len(output)) for start, end in ranges
    ):
        return {"status": "NOT VERIFIED", "reason": "unreliable_output_mapping"}
    observed = b"\n\n".join(
        output[start - offset : end - offset] for start, end in ranges
    )
    if observed == expected.encode("utf-8"):
        return {"status": "PASS", "reason": "independent_region_text_match"}
    return {
        "status": "FAIL",
        "reason": "independent_region_text_mismatch",
        "observed_sha256": hashlib.sha256(observed).hexdigest(),
    }


def _overlaps(a, b) -> bool:
    return max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])


def _contains(a, b) -> bool:
    return a[0] <= b[0] <= b[2] <= a[2] and a[1] <= b[1] <= b[3] <= a[3]


def valid_math_delimiters(text: str) -> bool:
    """Validate an annotated math fragment, not arbitrary prose or TeX."""
    opened = None
    for match in _DOLLAR.finditer(text):
        marker = match[1]
        if marker not in ("$", "$$"):
            return False
        if opened is None:
            opened = marker
        elif opened == marker:
            opened = None
        else:
            return False
    return opened is None
