"""Closed schemas for native strict output receipts (not general JSON sanitisation)."""

import math
import re
import sys

from anydoc2md.output_qa.scientific_polynomial import parse_expression
from anydoc2md.output_qa.strict_media import has_encoded_media
from anydoc2md.scientific_budget import ScientificBudget
from anydoc2md.output_qa.scientific_fraction_evidence import SPATIAL_RECEIPTS
from anydoc2md.output_qa.scientific_discovery_receipt import DISCOVERY_QUALITY_CONTRACT, valid_discovery
from anydoc2md.output_qa.scientific_spatial_receipt import fraction_source_parts
from anydoc2md.output_qa.scientific_reconstruction import valid_expression

def fields(value, required: str, optional: str = "") -> bool:
    mandatory = set(required.split())
    return isinstance(value, dict) and mandatory <= value.keys() <= mandatory | set(
        optional.split()
    )


def _unsafe_field(value, path: str = "$") -> str | None:
    if isinstance(value, dict):
        for key, child in value.items():
            if has_encoded_media(key):
                return path + " (field name)"
            problem = _unsafe_field(
                child, f"{path}.{key}" if key.isidentifier() else f"{path}.[field]"
            )
            if problem is not None:
                return problem
        return None
    if isinstance(value, list):
        if len(value) >= 8 and all(
            type(item) is int and 0 <= item < 256 for item in value
        ):
            return path
        for index, item in enumerate(value):
            problem = _unsafe_field(item, f"{path}[{index}]")
            if problem is not None:
                return problem
        return None
    if isinstance(value, str):
        return path if has_encoded_media(value) else None
    if isinstance(value, float):
        return None if value == value and abs(value) != float("inf") else path
    return None if value is None or type(value) in {int, bool} else path


def _rows(values, required: str, optional: str = "") -> bool:
    return isinstance(values, list) and all(
        fields(row, required, optional) for row in values
    )


def _numbers(values, count: int) -> bool:
    return (
        isinstance(values, list)
        and len(values) == count
        and all(type(x) in {int, float} for x in values)
    )


def _digest(value) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _removed(value) -> bool:
    return _rows(value, "page bbox text reason", "signature threshold") and all(
        type(row["page"]) is int
        and _numbers(row["bbox"], 4)
        and isinstance(row["text"], str)
        and row["reason"]
        in {
            "repeated edge furniture",
            "isolated decorative punctuation",
            "below min_text_len",
        }
        and ("threshold" not in row or type(row["threshold"]) is int)
        and (
            "signature" not in row
            or (
                isinstance(row["signature"], list)
                and len(row["signature"]) == 2
                and all(isinstance(item, str) for item in row["signature"])
            )
        )
        for row in value
    )


def _visual(value) -> bool:
    if not fields(
        value, "contract image_fidelity omitted_raster_placements unresolved_shadings"
    ):
        return False
    if (
        value["contract"] != "strict-image-omissions-2"
        or value["image_fidelity"] != "NOT APPLICABLE"
    ):
        return False
    for key, kinds in (
        ("omitted_raster_placements", {"fill-image", "fill-imgmask"}),
        ("unresolved_shadings", {"fill-shade"}),
    ):
        if not _rows(value[key], "page bbox kind status"):
            return False
        for row in value[key]:
            bounds = row["bbox"]
            if (
                type(row["page"]) is not int
                or row["page"] < 1
                or row["kind"] not in kinds
                or row["status"] != "NOT VERIFIED"
                or not isinstance(bounds, list)
                or len(bounds) != 4
                or not all(type(x) in {int, float} for x in bounds)
            ):
                return False
    return True


_ADAPTER = "method_name method_version command_invoked exit_code staging_dir timing_ms status stderr error_message markdown_chars"


def _adapter(value) -> bool:
    return (
        fields(value, _ADAPTER)
        and all(
            type(value[k]) is int for k in ("exit_code", "timing_ms", "markdown_chars")
        )
        and all(
            isinstance(value[k], str)
            for k in set(_ADAPTER.split())
            - {"exit_code", "timing_ms", "markdown_chars", "staging_dir"}
        )
        and (value["staging_dir"] is None or isinstance(value["staging_dir"], str))
    )


def _quality(value) -> bool:
    return (
        fields(
            value,
            "contract geometry_contract math_contract receipt_math_emitted source_sha256 reference_sha256 "
            "diagnostic_markdown_sha256 adapter adapter_version pymupdf options execution structure image_fidelity "
            "scientific_fidelity consumer_eligible disposition reason pages regions reference_checks "
            "statistics adtm_version",
            "executable_provenance",
        )
        and _options(value["options"])
        and value["contract"] == (
            DISCOVERY_QUALITY_CONTRACT if value["options"].get("discover_math") else "scientific-quality-3"
        )
        and value["consumer_eligible"] is False
        and _diagnostic_verdicts(value)
        and _digest(value["source_sha256"])
        and _digest(value["diagnostic_markdown_sha256"])
        and (value["reference_sha256"] is None or _digest(value["reference_sha256"]))
        and _rows(value["pages"], "page dimensions rotation")
        and _rows(value["regions"], "id page bbox reasons status", "output_range proposal")
        and valid_discovery(value)
        and _rows(
            value["reference_checks"],
            "id page bbox evidence_type output_ranges status reason",
            "observed_sha256 mapping literal structural reconstruction",
        )
        and all(
            row.get("reconstruction") is None or _mapped_reconstruction(value, row)
            for row in value["reference_checks"]
        )
        and value["receipt_math_emitted"]
        is any(
            row.get("reconstruction") is not None for row in value["reference_checks"]
        )
        and _provenance(value.get("executable_provenance"))
        and fields(
            value["statistics"],
            "page_count geometry_peak_page_json_bytes elapsed_ms image_bytes_exported page_renders",
            "regions_bytes region_count",
        )
        and _statistics(value["statistics"])
    )


_VERDICTS = frozenset({"PASS", "FAIL", "NOT VERIFIED"})
_DOCUMENT_VERDICTS = {
    "execution": "PASS",
    "structure": "NOT VERIFIED",
    "image_fidelity": "NOT APPLICABLE",
    "disposition": "diagnostic_only",
    "reason": "scientific_document_coverage_not_verified",
}


def _diagnostic_verdicts(value) -> bool:
    # Verdicts are closed tokens, and the document-level ones are fixed by the
    # diagnostic-only contract or derived from the rows, never asserted.
    rows = value["reference_checks"]
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        return False
    if any(
        type(row.get(key, "NOT VERIFIED")) is not str
        or row.get(key, "NOT VERIFIED") not in _VERDICTS
        for row in rows
        for key in ("status", "mapping", "literal", "structural")
    ):
        return False
    fidelity = "FAIL" if any(row.get("status") == "FAIL" for row in rows) else "NOT VERIFIED"
    return value["scientific_fidelity"] == fidelity and all(
        value[key] == expected for key, expected in _DOCUMENT_VERDICTS.items()
    )


def _statistics(value) -> bool:
    # Counts are non-negative ints; wall time is the one unreplayed field, so
    # it must at least be a finite non-negative number, not free text.
    elapsed = value["elapsed_ms"]
    return (
        # Finite means representable as a float64, so consumers never read
        # Infinity; comparing against float max cannot overflow for big ints.
        (type(elapsed) is int or (type(elapsed) is float and math.isfinite(elapsed)))
        and 0 <= elapsed <= sys.float_info.max
        and all(
            type(item) is int and item >= 0
            for key, item in value.items()
            if key != "elapsed_ms"
        )
    )


def _options(value) -> bool:
    if (
        not fields(value, "image_policy profile reference", "budget reconstruct discover_math")
        or value["image_policy"] != "omit_strict"
        or type(value["reference"]) is not bool
    ):
        return False
    if value["profile"] == "standard":
        return not ({"budget", "reconstruct", "discover_math"} & value.keys())
    budget = value.get("budget")
    return (
        value["profile"] == "scientific"
        and type(value.get("reconstruct")) is bool
        and ("discover_math" not in value or (
            value["discover_math"] is True and not value["reference"] and not value["reconstruct"]
        ))
        and isinstance(budget, dict)
        and budget.keys() == ScientificBudget.__dataclass_fields__.keys()
        and all(type(item) is int and item > 0 for item in budget.values())
    )


def _provenance(value) -> bool:
    return (
        fields(
            value, "contract manifest_sha256 file_count git_revision dirty dependencies"
        )
        and value["contract"] == "adtm-executable-source-1"
        and _digest(value["manifest_sha256"])
        and type(value["file_count"]) is int
        and value["file_count"] > 0
        and value["dirty"] in {None, False, True}
        and fields(value["dependencies"], "PyMuPDF markdown-it-py beautifulsoup4")
    )


def _reconstruction(value) -> bool:
    return (
        fields(
            value,
            "contract source_sha256 page block glyph_ids literal_output_range expression kind status transformation",
            "power_owners",
        )
        and value["contract"] == "scientific-reconstruction-1"
        and _digest(value["source_sha256"])
        and type(value["page"]) is int
        and value["page"] > 0
        and isinstance(value["block"], str)
        and all(_indices(item, 4) for item in value["glyph_ids"])
        and _indices(value["literal_output_range"], 2)
        and value["literal_output_range"][0] < value["literal_output_range"][1]
        and valid_expression(value["kind"], value["expression"])
        and value["status"] == "PASS"
        and value["transformation"] == "independently_witnessed_latex_1"
    )


def _indices(value, size: int) -> bool:
    return (
        isinstance(value, list)
        and len(value) == size
        and all(type(x) is int and x >= 0 for x in value)
    )


def _mapped_reconstruction(quality, row) -> bool:
    item = row["reconstruction"]
    if isinstance(item, dict) and item.get("kind") in tuple(SPATIAL_RECEIPTS):
        try:
            fraction_source_parts(quality, row)
        except ValueError:
            return False
        return _digest(quality["reference_sha256"])
    if not _reconstruction(item):
        return False
    glyphs = [tuple(glyph) for glyph in item["glyph_ids"]]
    if item["kind"] == "polynomial":
        parsed = parse_expression(item["expression"])
        owners = item.get("power_owners")
        geometry_ok = (
            parsed is not None and len(glyphs) == len(parsed.literal)
            and isinstance(owners, list) and all(_indices(pair, 2) for pair in owners)
            and tuple(map(tuple, owners)) == parsed.owners
            and all(glyph[0] == glyphs[0][0] for glyph in glyphs)
        )
    else:
        geometry_ok = (
            "power_owners" not in item
            and len(glyphs) == (2 if item["kind"] == "raised_power" else 4)
            and all(glyph[:2] == glyphs[0][:2] for glyph in glyphs)
        )
    return (
        geometry_ok
        and sorted(set(glyphs)) == glyphs
        and item["source_sha256"] == quality["source_sha256"]
        and type(row["page"]) is int
        and item["page"] == row["page"]
        and item["block"] == f"p{item['page']}/b{glyphs[0][0]}"
        and row["output_ranges"] == [item["literal_output_range"]]
        and all(
            row.get(field) == "PASS"
            for field in ("status", "mapping", "literal", "structural")
        )
    )


def _result(value) -> bool:
    if not fields(
        value,
        "contract source_path winner winner_staging_dir promoted traits selection judge_verdict "
        "remediation_plan audit_history audit_mode adapter_results adapter_timing_ms escalated extraction_options "
        "image_fidelity image_count_basis output_validation_error diagnostic_completed",
    ):
        return False
    selection = value["selection"]
    return (
        value["contract"] == "strict-tournament-1"
        and value["judge_verdict"] is None
        and value["remediation_plan"] is None
        and _rows(
            value["audit_history"], "adapter_name status penalty_points rescored_total"
        )
        and _rows(value["adapter_results"], _ADAPTER)
        and all(map(_adapter, value["adapter_results"]))
        and fields(
            value["traits"],
            "file_type page_count image_count table_count word_count is_scanned "
            "is_image_heavy is_table_heavy is_multi_column is_text_only has_math",
        )
        and fields(
            selection,
            "winner winner_score near_tie near_tie_adapters ranked disqualified",
        )
        and _rows(
            selection["ranked"],
            "adapter_name total_score check_scores check_count fail_count warn_count pass_count",
        )
        and _options(value["extraction_options"])
    )


_VALIDATORS = {
    "omitted-visuals.json": _visual,
    "removed-blocks.json": _removed,
    "adapter_result.json": _adapter,
    "scientific-quality.json": _quality,
    "anydoc2md-result.json": _result,
}


class InvalidStrictSidecar(ValueError):
    """A closed output receipt failed validation."""


def validate_sidecar(name: str, payload) -> None:
    validator = _VALIDATORS.get(name)
    try:
        if validator is not None and validator(payload):
            problem = _unsafe_field(payload)
            if problem is None:
                return
            raise InvalidStrictSidecar(
                f"Invalid strict sidecar: {name} at {problem}: unsafe value or encoded media"
            )
    except (KeyError, TypeError, RecursionError):
        pass
    raise InvalidStrictSidecar(f"Invalid strict sidecar: {name}: schema mismatch")
