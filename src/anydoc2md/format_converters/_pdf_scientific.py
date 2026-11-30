"""Write protected diagnostic Markdown and a compact, source-bound quality receipt."""

import json
import re
import time
from collections import defaultdict
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

from anydoc2md.extraction import ExtractionOptions
from anydoc2md.format_converters._pdf_scientific_geometry import (
    GEOMETRY_CONTRACT,
    block_risks,
    block_text,
    file_sha256,
    iter_geometry,
)
from anydoc2md.output_qa.scientific_reference import (
    MATH_CONTRACT,
    compare_witness,
    load_references,
)

QUALITY_FILE = "scientific-quality.json"
QUALITY_CONTRACT = "scientific-quality-1"


def write_diagnostic(source: Path, directory: Path, options: ExtractionOptions) -> None:
    started = time.perf_counter()
    source_digest = file_sha256(source)
    by_page = defaultdict(list)
    reference_digest = None
    if options.reference is not None:
        witnesses, reference_digest = load_references(options.reference, source_digest)
        for witness in witnesses:
            by_page[witness.page].append(witness)
    regions, checks, pages = [], [], []
    peak_geometry = 0
    with (directory / "index.md").open("wb") as output:
        for geometry in iter_geometry(source, source_digest):
            number = geometry["page"]
            pages.append(
                {
                    "page": number,
                    "dimensions": geometry["size"],
                    "rotation": geometry["rotation"],
                }
            )
            peak_geometry = max(
                peak_geometry,
                len(json.dumps(geometry, ensure_ascii=False).encode("utf-8")),
            )
            start = output.tell()
            content, blocks = _protected_page(geometry, start)
            output.write(content)
            regions.extend(_regions(geometry, blocks))
            checks.extend(
                compare_witness(ref, blocks, content, offset=start)
                for ref in by_page.pop(number, ())
            )
    if by_page:
        raise ValueError("Scientific reference names a page outside the input")
    if file_sha256(source) != source_digest:
        raise ValueError("Scientific source changed during conversion")
    _write_quality(
        directory,
        ReceiptEvidence(
            source_digest,
            reference_digest,
            pages,
            regions,
            checks,
            peak_geometry,
            round((time.perf_counter() - started) * 1000, 3),
        ),
        options,
    )


def _protected_page(geometry: dict, offset: int) -> tuple[bytes, list[dict]]:
    data = bytearray()
    rows = []
    for index, block in enumerate(geometry["blocks"]):
        text = block_text(block)
        if not text.strip():
            continue
        longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
        fence = b"`" * max(3, longest + 1)
        data.extend(fence + b"\n")
        start = offset + len(data)
        data.extend(text.encode("utf-8"))
        rows.append(
            {
                "id": f"p{geometry['page']}/b{index}",
                "page": geometry["page"],
                "bbox": block["bbox"],
                "output_range": (start, offset + len(data)),
                "reasons": block_risks(block, text),
            }
        )
        data.extend(b"\n" + fence + b"\n\n")
    return bytes(data), rows


def _regions(geometry: dict, blocks: list[dict]) -> list[dict]:
    page = geometry["page"]
    rows = [row | {"status": "NOT VERIFIED"} for row in blocks if row["reasons"]]
    for index, (kind, bbox) in enumerate(geometry["visual_paint"]):
        rows.append(
            {
                "id": f"p{page}/paint{index}",
                "page": page,
                "bbox": bbox,
                "status": "NOT VERIFIED",
                "reasons": ["visual_dependency_unresolved", kind],
            }
        )
    for path in geometry["drawings"]:
        # Every painted path is recorded: filled bars, arrows and diagrams
        # carry the same unresolved vector semantics as stroked ones.
        rule = _rule_axis(path)
        kinds = {item[0] for item in path["items"]}
        reason = "vector_semantics_unresolved"
        if rule == "horizontal":
            reason = (
                "stacked_fraction_candidate"
                if _nearby_stack(path["bbox"], blocks)
                else "horizontal_stroke_candidate"
            )
        elif "re" in kinds or len(path["items"]) >= 3:
            reason = "grid_or_diagram_candidate"
        rows.append(
            {
                "id": f"p{page}/draw{path['seqno']}",
                "page": page,
                "bbox": path["bbox"],
                "status": "NOT VERIFIED",
                "reasons": [reason],
            }
        )
    return rows + _grid_candidates(page, geometry["drawings"])


def _rule_axis(path: dict) -> str | None:
    if len(path["items"]) != 1:
        return None
    kind = path["items"][0][0]
    if kind == "l" and path["type"] in {"s", "fs"}:
        tolerance = 0.75
    elif kind == "re" and path["type"] in {"f", "fs"}:
        tolerance = 2
    else:
        return None
    x0, y0, x1, y1 = path["bbox"]
    width, height = x1 - x0, y1 - y0
    if height <= tolerance and width >= max(3, 4 * height):
        return "horizontal"
    if width <= tolerance and height >= max(3, 4 * width):
        return "vertical"
    return None


def _nearby_stack(stroke, blocks: list[dict]) -> bool:
    x0, y0, x1, y1 = stroke
    above, below = False, False
    for row in blocks:
        a, b, c, d = row["bbox"]
        if a >= x1 or c <= x0 or c - a > 2 * (x1 - x0):
            continue
        above |= 0 <= y0 - d <= 12
        below |= 0 <= b - y1 <= 12
    return above and below


def _grid_candidates(page: int, drawings: list[dict]) -> list[dict]:
    horizontal, vertical = defaultdict(list), []
    for path in drawings:
        rule = _rule_axis(path)
        x0, y0, x1, y1 = path["bbox"]
        if rule == "horizontal" and x1 - x0 >= 20:
            horizontal[round(x0), round(x1)].append((y0 + y1) / 2)
        elif rule == "vertical":
            vertical.append(((x0 + x1) / 2, y0, y1))
    rows = []
    for (x0, x1), ordinates in horizontal.items():
        ordinates = sorted(set(ordinates))
        start = 0
        while start < len(ordinates):
            stop = start + 1
            while stop < len(ordinates) and ordinates[stop] - ordinates[stop - 1] <= 50:
                stop += 1
            top, bottom = ordinates[start], ordinates[stop - 1]
            boundaries = list(
                zip(ordinates[start : stop - 1], ordinates[start + 1 : stop])
            )
            columns = {
                round(x)
                for x, a, b in vertical
                if x0 - 1 <= x <= x1 + 1
                and any(a <= c + 1 and b >= d - 1 for c, d in boundaries)
            }
            if stop - start >= 3 and len(columns) >= 3:
                rows.append(
                    {
                        "id": f"p{page}/grid{len(rows)}",
                        "page": page,
                        "bbox": (x0, top, x1, bottom),
                        "status": "NOT VERIFIED",
                        "reasons": ["table_grid_candidate"],
                    }
                )
            start = stop
    return rows


@dataclass(frozen=True)
class ReceiptEvidence:
    source_digest: str
    reference_digest: str | None
    pages: list[dict]
    regions: list[dict]
    checks: list[dict]
    peak_geometry: int
    elapsed_ms: float


def _write_quality(
    directory: Path, evidence: ReceiptEvidence, options: ExtractionOptions
) -> None:
    from anydoc2md.format_converters.adapters.inhouse import METHOD_NAME, METHOD_VERSION

    import fitz

    payload = {
        "contract": QUALITY_CONTRACT,
        "geometry_contract": GEOMETRY_CONTRACT,
        "math_contract": MATH_CONTRACT,
        "math_emitted": False,
        "source_sha256": evidence.source_digest,
        "reference_sha256": evidence.reference_digest,
        "output_sha256": file_sha256(directory / "index.md"),
        "adapter": METHOD_NAME,
        "adapter_version": METHOD_VERSION,
        "pymupdf": fitz.VersionBind,
        "options": options.to_dict(),
        "execution": "PASS",
        "structure": "NOT VERIFIED",
        "image_fidelity": "NOT APPLICABLE",
        "scientific_fidelity": (
            "FAIL"
            if any(row["status"] == "FAIL" for row in evidence.checks)
            else "NOT VERIFIED"
        ),
        "consumer_eligible": False,
        "disposition": "diagnostic_only",
        "reason": "scientific_document_coverage_not_verified",
        "pages": evidence.pages,
        "regions": evidence.regions,
        "reference_checks": evidence.checks,
        "statistics": {
            "page_count": len(evidence.pages),
            "geometry_peak_page_json_bytes": evidence.peak_geometry,
            "elapsed_ms": evidence.elapsed_ms,
            "image_bytes_exported": 0,
            "page_renders": 0,
        },
    }
    try:
        payload["adtm_version"] = metadata.version("any-doc-to-md")
    except metadata.PackageNotFoundError:
        payload["adtm_version"] = None
    (directory / QUALITY_FILE).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
