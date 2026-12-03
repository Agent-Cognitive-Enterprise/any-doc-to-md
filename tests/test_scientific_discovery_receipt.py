"""Closed schema and matching staged bytes for reference-free discovery."""

from copy import deepcopy
from io import BytesIO
from types import SimpleNamespace

import fitz
import pytest

from anydoc2md.extraction import ExtractionOptions
from anydoc2md.isolated_conversion import _publish_diagnostic
from anydoc2md.output_qa.scientific_discovery_receipt import verify_discovery_ranges
from anydoc2md.output_qa.scientific_fixed_point import encloses_centipoints, quantise_box
from anydoc2md.output_qa.strict_sidecars import _options, validate_sidecar

from .test_scientific_discovery import _run


@pytest.fixture(scope="module")
def produced(tmp_path_factory):
    root = tmp_path_factory.mktemp("discovery-receipt")
    source = root / "receipt.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((20, 25), "a=b")
        page.insert_text((20, 55), "c=d")
        page.draw_line((21, 19), (30, 28))
        doc.save(source)
    receipt, _, _ = _run(root, source)
    return receipt, next((root / "staging").rglob("index.md")).parent


@pytest.mark.parametrize("defect", [
    "overlap", "unknown_rule", "diagonal_rule", "short_rule", "thick_rule", "tall_for_width",
    "bbox", "latex", "reasons", "disabled", "old_contract",
])
def test_closed_discovery_schema_rejects_forged_claims(produced, defect):
    receipt = deepcopy(produced[0])
    validate_sidecar("scientific-quality.json", receipt)
    first, second = [r for r in receipt["regions"] if "proposal" in r]
    part = first["proposal"]
    if defect == "overlap":
        start, end = second["proposal"]["glyph_ranges"][0]
        part["glyph_ranges"][-1] = [start - 1, end]
    elif defect == "unknown_rule":
        part["rule_ids"] = ["p1/draw99999"]
    elif defect in {"diagonal_rule", "short_rule", "thick_rule", "tall_for_width"}:
        draw = next(r for r in receipt["regions"] if "/draw" in r["id"])
        first["bbox"], part["box_cpt"] = [0, 0, 150, 150], [0, 0, 15000, 15000]
        part["rule_ids"] = [draw["id"]]
        original = draw["bbox"]
        draw.update(reasons=["horizontal_stroke_candidate"], bbox=[20, 20, 40, 21])
        validate_sidecar("scientific-quality.json", receipt)
        draw["bbox"] = {
            "diagonal_rule": original,
            "short_rule": [20, 20, 22.9, 20.2],
            "thick_rule": [20, 20, 40, 21.6],
            "tall_for_width": [20, 20, 30, 21.1],
        }[defect]
    elif defect == "bbox":
        first["bbox"][0] += 1
    elif defect == "latex":
        part["expression"] = r"$\text{abc}$"
    elif defect == "reasons":
        first["reasons"].extend(["interleaved_source_glyphs", "competing_math_regions"])
    elif defect == "disabled":
        del receipt["options"]["discover_math"]
        receipt["contract"] = "scientific-quality-3"
    elif defect == "old_contract":
        receipt["contract"] = "scientific-quality-3"
    with pytest.raises(ValueError, match="Invalid strict sidecar"):
        validate_sidecar("scientific-quality.json", receipt)


@pytest.mark.parametrize(("start", "end", "error"), [
    (0, 1, "glyph"), (1, 2, "range"), (0, 5, "range"),
])
def test_staged_readback_rejects_invalid_byte_slices(start, end, error):
    receipt = {"regions": [{"proposal": {"glyph_ranges": [[start, end]]}}]}
    with pytest.raises(ValueError, match=f"staged math discovery {error}"):
        verify_discovery_ranges(receipt, BytesIO(b" "), 1 if end < 5 else 5)


def test_staged_readback_accepts_one_multibyte_glyph():
    staged = "≥".encode()
    receipt = {"regions": [{"proposal": {"glyph_ranges": [[0, len(staged)]]}}]}
    verify_discovery_ranges(receipt, BytesIO(staged), len(staged))


@pytest.mark.parametrize("requested_source", [None, "f" * 64])
def test_publish_rejects_discovery_mode_or_source_mismatch(produced, requested_source, tmp_path):
    receipt, stage = produced
    assert receipt["source_sha256"] != requested_source
    result = SimpleNamespace(adapter_results=[
        SimpleNamespace(status="ok", staging_dir=stage, markdown_path=stage / "index.md"),
    ])
    payload = {"adapter_results": [{}]}
    _publish_diagnostic(result, tmp_path, payload, discovery_source=requested_source)
    assert not (tmp_path / "scientific-quality.json").exists()
    assert "requested source and mode" in payload["output_validation_error"]
    assert payload["adapter_results"][0]["status"] == "output_rejected"


def test_discovery_options_are_boolean_and_exclude_reconstruction():
    with pytest.raises(ValueError, match="enabled or disabled"):
        ExtractionOptions("omit_strict", "scientific", discover_math="yes")
    options = ExtractionOptions("omit_strict", "scientific", discover_math=True).to_dict()
    assert _options(options)
    assert not _options(dict(options, reconstruct=True))
    assert not _options(dict(options, discover_math=False))


def _proposal_edit(receipt, edit):
    first = next(r for r in receipt["regions"] if "proposal" in r)
    part = first["proposal"]
    if edit == "v4_contract":
        receipt["contract"] = "scientific-quality-4"
    elif edit == "v5_contract":
        receipt["contract"] = "scientific-quality-5"
    elif edit == "v4_float_bounds":
        part["glyph_bounds"] = [[b / 100 for b in box] for box in part.pop("glyph_bounds_cpt")]
    elif edit == "float_cpt":
        part["glyph_bounds_cpt"][0][0] = float(part["glyph_bounds_cpt"][0][0])
    elif edit == "bool_cpt":
        part["box_cpt"][1] = True
    elif edit == "missing_box":
        del part["box_cpt"]
    elif edit == "box_one_cpt_inward":
        part["box_cpt"][0] += 1
    elif edit == "box_one_cpt_outward":
        part["box_cpt"][0] -= 1  # Valid enclosure, but not the row bbox's quantisation.
    elif edit.startswith("glyph_one_cpt_outside_"):
        edge = int(edit[-1])  # Lower edges move down by 1, upper edges up by 1.
        part["glyph_bounds_cpt"][0][edge] = part["box_cpt"][edge] + (1 if edge >= 2 else -1)
    elif edit == "oversized_with_bounds":
        part["glyph_count"] = 257
        first["reasons"] = ["reference_free_math_candidate", "proposal_glyph_limit"]
        part["parse_status"], part["expression"], part["glyph_ranges"] = "abstained", None, []
    elif edit == "bounds_count_mismatch":
        part["glyph_bounds_cpt"].pop()
    elif edit == "inverted_glyph":
        box = part["glyph_bounds_cpt"][0]
        box[0], box[2] = box[2] + 1, box[0]
    elif edit == "short_glyph_box":
        part["glyph_bounds_cpt"][0] = part["glyph_bounds_cpt"][0][:3]
    elif edit == "boundary_glyph":
        part["glyph_bounds_cpt"][0] = list(part["box_cpt"])
    return receipt


@pytest.mark.parametrize("edit", [
    "v4_contract", "v5_contract", "v4_float_bounds", "float_cpt", "bool_cpt", "missing_box", "box_one_cpt_inward",
    "box_one_cpt_outward", "glyph_one_cpt_outside_0", "glyph_one_cpt_outside_1",
    "glyph_one_cpt_outside_2", "glyph_one_cpt_outside_3", "inverted_glyph", "short_glyph_box",
    "oversized_with_bounds", "bounds_count_mismatch",
])
def test_v6_centipoint_claims_reject_old_or_malformed_coordinates(produced, edit):
    receipt = _proposal_edit(deepcopy(produced[0]), edit)
    with pytest.raises(ValueError, match="Invalid strict sidecar"):
        validate_sidecar("scientific-quality.json", receipt)


def test_v6_glyph_box_equal_to_proposal_box_is_contained(produced):
    receipt = _proposal_edit(deepcopy(produced[0]), "boundary_glyph")
    validate_sidecar("scientific-quality.json", receipt)


def test_v6_oversized_control_is_valid_without_boxes(produced):
    # Positive control for "oversized_with_bounds": only the kept boxes are wrong.
    receipt = _proposal_edit(deepcopy(produced[0]), "oversized_with_bounds")
    part = next(r for r in receipt["regions"] if "proposal" in r)["proposal"]
    part["glyph_bounds_cpt"] = []
    validate_sidecar("scientific-quality.json", receipt)


def test_produced_v6_receipt_uses_outward_integer_boxes(produced):
    receipt = produced[0]
    assert receipt["contract"] == "scientific-quality-6"
    for row in (r for r in receipt["regions"] if "proposal" in r):
        part = row["proposal"]
        assert all(type(n) is float or type(n) is int for n in row["bbox"])
        assert part["box_cpt"] == quantise_box(row["bbox"])
        assert part["glyph_bounds_cpt"] and all(
            all(type(n) is int for n in box) and encloses_centipoints(part["box_cpt"], box)
            for box in part["glyph_bounds_cpt"]
        )


@pytest.mark.parametrize("expression", [
    r"$x = \therefore y$", r"$\therefore \therefore x = 2$", r"$x = \therefore\therefore$",
    r"$\therefore$", r"$\therefore x+1$", r"$\therefore x = 2\quad (y < 0)$",
    r"$\therefore \frac{x=1}{2}$", r"$\therefore (x=1)$", r"$ $",
    r"$\therefore x = 2 ($", r"$\therefore = x$", r"$\therefore x =$", r"$\therefore (x] = 1$",
    r"$\therefore x = 1)$",
])
def test_v6_rejects_forged_conclusion_syntax(produced, expression):
    receipt = deepcopy(produced[0])
    part = next(r for r in receipt["regions"] if "proposal" in r)["proposal"]
    part.update(parse_status="parsed_unverified", expression=r"$\therefore \frac{x}{2} = 1$")
    validate_sidecar("scientific-quality.json", receipt)
    part["expression"] = expression
    with pytest.raises(ValueError, match="Invalid strict sidecar"):
        validate_sidecar("scientific-quality.json", receipt)
