"""Write protected diagnostic Markdown and a compact, source-bound quality receipt."""

import json
import re
import shutil
import time
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryFile
from typing import BinaryIO

from anydoc2md.extraction import ExtractionOptions
from anydoc2md.format_converters._pdf_scientific_geometry import (
    GEOMETRY_CONTRACT,
    GeometrySelection,
    block_risks,
    block_text,
    file_sha256,
    iter_geometry,
)
from anydoc2md.output_qa.scientific_fraction_evidence import SPATIAL_REFERENCES
from anydoc2md.output_qa.scientific_discovery import discover_regions
from anydoc2md.output_qa.scientific_discovery_geometry import validate_page
from anydoc2md.output_qa.scientific_discovery_receipt import DISCOVERY_QUALITY_CONTRACT
from anydoc2md.output_qa.scientific_reference import (
    MATH_CONTRACT,
    compare_witness,
    parse_references,
    read_reference_bytes,
)
from anydoc2md.output_qa.scientific_reconstruction import diagnostic_expression
from anydoc2md.format_converters._pdf_scientific_geometry import block_text as source_block_text
from anydoc2md.format_converters._pdf_visibility import Spatial
from anydoc2md.scientific_budget import ResourceExceeded
from anydoc2md.scientific_provenance import executable_provenance

QUALITY_FILE = "scientific-quality.json"
QUALITY_CONTRACT = "scientific-quality-3"


def write_diagnostic(source: Path, directory: Path, options: ExtractionOptions) -> None:
    started = time.perf_counter()
    budget = options.budget
    if source.stat().st_size > budget.source_bytes:
        raise ResourceExceeded("scientific source byte limit exceeded")
    source_digest = file_sha256(source)
    by_page = defaultdict(list)
    reference_digest = None
    if options.reference is not None:
        reference = read_reference_bytes(options.reference, budget.receipt_bytes)
        witnesses, reference_digest = parse_references(reference, source_digest)
        for witness in witnesses:
            by_page[witness.page].append(witness)
    checks, pages = [], []
    fraction_pages = {page for page, refs in by_page.items() if any(
        ref.structure and ref.structure.kind in SPATIAL_REFERENCES for ref in refs
    )}
    peak_geometry = region_count = 0
    supplemental = iter_geometry(
        source, source_digest, budget, selection=GeometrySelection(
            certify_prefix=True,
            page_numbers=fraction_pages if not options.reconstruct else (),
            outline_pages=fraction_pages,
        ),
    )
    selection = GeometrySelection(
        certify_prefix=options.reconstruct or options.discover_math,
        outline_pages=None if options.discover_math else fraction_pages if options.reconstruct else (),
    )
    with (
        closing(supplemental),
        TemporaryFile(dir=directory) as regions,
        (directory / "index.md").open("wb") as output,
    ):
        for geometry in iter_geometry(source, source_digest, budget, selection=selection):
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
                _geometry_size(geometry, budget),
            )
            start = output.tell()
            content, blocks = _protected_page(geometry, start)
            output.write(content)
            for row in _regions(geometry, blocks, discover=options.discover_math):
                regions.write((b"," if region_count else b"") + _encoded(row))
                region_count += 1
                if regions.tell() > budget.receipt_bytes:
                    raise ResourceExceeded("scientific region receipt limit exceeded")
            fraction_geometry, fraction_blocks = geometry, blocks
            if not options.reconstruct and number in fraction_pages:
                fraction_geometry = next(supplemental)
                peak_geometry = max(peak_geometry, _geometry_size(fraction_geometry, budget))
                rechecked, fraction_blocks = _protected_page(fraction_geometry, start)
                if rechecked != content or fraction_geometry["page"] != number:
                    raise ValueError("Scientific fraction visibility did not preserve page mapping")
            for ref in by_page.pop(number, ()):
                is_fraction = ref.structure and ref.structure.kind in SPATIAL_REFERENCES
                check = compare_witness(
                    ref, fraction_blocks if is_fraction else blocks, content, offset=start,
                    geometry=fraction_geometry if is_fraction else geometry,
                )
                if options.reconstruct and "reconstruction" not in check:
                    check["reconstruction"] = diagnostic_expression(ref, check, blocks, source_digest)
                if not options.reconstruct:
                    check.pop("reconstruction", None)
                checks.append(check)
            if output.tell() + regions.tell() * 2 > budget.scratch_bytes:
                raise ResourceExceeded("scientific scratch byte limit exceeded")
            if time.perf_counter() - started >= budget.wall_seconds:
                raise ResourceExceeded("scientific cooperative deadline exceeded")
        output.flush()
        if by_page:
            raise ValueError("Scientific reference names a page outside the input")
        if file_sha256(source) != source_digest:
            raise ValueError("Scientific source changed during conversion")
        _write_quality(directory, ReceiptEvidence(
            source_digest, reference_digest, pages, checks, peak_geometry,
            round((time.perf_counter() - started) * 1000, 3), region_count,
        ), regions, options)


def _geometry_size(geometry, budget) -> int:
    size = len(json.dumps(geometry, ensure_ascii=False).encode("utf-8"))
    if size > budget.page_geometry_bytes:
        raise ResourceExceeded("scientific serialized page geometry limit exceeded")
    return size


def _encoded(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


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
                "line_count": len(block["lines"]),
                "source_sha256": geometry["source_sha256"],
                "source_literal": source_block_text(block),
                "glyphs": list(_mapped_glyphs(block, index, start)),
            }
        )
        data.extend(b"\n" + fence + b"\n\n")
    return bytes(data), rows


def _mapped_glyphs(block, index, position):
    for li, line in enumerate(block["lines"]):
        position += int(li > 0)  # block_text inserts one newline between lines.
        for si, span in enumerate(line["spans"]):
            for ci, ch in enumerate(span["chars"]):
                literal = ch["c"]
                end = position + len(literal.encode("utf-8"))
                if not literal.isspace():
                    yield {
                        "id": [index, li, si, ci], "text": literal,
                        "bbox": ch.get("ink_bbox", ch["bbox"]), "origin": ch["origin"],
                        "size": span["size"], "font": span.get("font", ""),
                        "direction": tuple(line["dir"]),
                        "visibility": ch["visibility"],
                        **({"outline_bbox": ch["outline_bbox"], "outline_evidence": ch["outline_evidence"]}
                           if "outline_evidence" in ch else {}),
                        "paint_seqnos": ch["paint_seqnos"],
                        "output_range": (position, end),
                    }
                position = end


def _regions(geometry: dict, blocks: list[dict], *, discover=False) -> list[dict]:
    page = geometry["page"]
    if discover:
        validate_page(geometry, blocks)
    rows = [
        {key: value for key, value in row.items()
         if key not in {"line_count", "glyphs", "source_sha256", "source_literal"}}
        | {"status": "NOT VERIFIED"}
        for row in blocks if row["reasons"]
    ]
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
    text_index = Spatial((row, row["bbox"]) for row in blocks)
    for path in geometry["drawings"]:
        # Every painted path is recorded: filled bars, arrows and diagrams
        # carry the same unresolved vector semantics as stroked ones.
        rule = _rule_axis(path)
        kinds = {item[0] for item in path["items"]}
        reason = "vector_semantics_unresolved"
        if rule == "horizontal":
            reason = (
                "stacked_fraction_candidate"
                if _nearby_stack(path["bbox"], text_index)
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
    grids = _grid_candidates(page, geometry["drawings"])
    return rows + grids + (discover_regions(geometry, blocks, grids) if discover else [])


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


def _nearby_stack(stroke, index: Spatial) -> bool:
    x0, y0, x1, y1 = stroke
    above, below = False, False
    for row in index.query((x0, y0 - 13, x1, y1 + 13)):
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
    checks: list[dict]
    peak_geometry: int
    elapsed_ms: float
    region_count: int


def _write_quality(
    directory: Path, evidence: ReceiptEvidence, regions: BinaryIO, options: ExtractionOptions
) -> None:
    from anydoc2md.format_converters.adapters.inhouse import METHOD_NAME, METHOD_VERSION

    import fitz

    payload = {
        "contract": DISCOVERY_QUALITY_CONTRACT if options.discover_math else QUALITY_CONTRACT,
        "geometry_contract": GEOMETRY_CONTRACT,
        "math_contract": MATH_CONTRACT,
        "receipt_math_emitted": any(row.get("reconstruction") for row in evidence.checks),
        "source_sha256": evidence.source_digest,
        "reference_sha256": evidence.reference_digest,
        "diagnostic_markdown_sha256": file_sha256(directory / "index.md"),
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
        "reference_checks": evidence.checks,
        "statistics": {
            "page_count": len(evidence.pages),
            "geometry_peak_page_json_bytes": evidence.peak_geometry,
            "elapsed_ms": evidence.elapsed_ms,
            "image_bytes_exported": 0,
            "page_renders": 0,
            "region_count": evidence.region_count,
            "regions_bytes": regions.tell(),
        },
        "executable_provenance": executable_provenance(),
    }
    try:
        payload["adtm_version"] = metadata.version("any-doc-to-md")
    except metadata.PackageNotFoundError:
        payload["adtm_version"] = None
    prefix = _encoded(payload)[:-1] + b',"regions":['
    if len(prefix) + regions.tell() + 3 > options.budget.receipt_bytes:
        raise ResourceExceeded("scientific quality receipt limit exceeded")
    if (directory / "index.md").stat().st_size + len(prefix) + regions.tell() * 2 + 3 > options.budget.scratch_bytes:
        raise ResourceExceeded("scientific scratch byte limit exceeded")
    regions.seek(0)
    with (directory / QUALITY_FILE).open("wb") as output:
        output.write(prefix)
        shutil.copyfileobj(regions, output)
        output.write(b"]}\n")
