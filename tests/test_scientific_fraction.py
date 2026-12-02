"""Source PDF controls for fraction reconstruction and receipt binding."""

import copy
import json
import os
from pathlib import Path

import fitz
import pytest

from anydoc2md import isolated_conversion
from anydoc2md.cli import main
from anydoc2md.extraction import ExtractionOptions
from anydoc2md.format_converters._pdf_scientific import (
    _protected_page,
    write_diagnostic,
)
from anydoc2md.format_converters._pdf_scientific_geometry import (
    file_sha256,
    iter_geometry,
)
from anydoc2md.isolated_conversion import (
    _pin_fraction_binding,
    _verify_diagnostic_binding,
)
from anydoc2md.output_qa.scientific_fraction import Bar, Fraction, GlyphRun
from anydoc2md.output_qa.scientific_polynomial import Polynomial
from anydoc2md.output_qa.scientific_fraction_evidence import fraction_source_parts
from anydoc2md.output_qa.scientific_reference import compare_witness, load_references
from anydoc2md.output_qa.strict_sidecars import InvalidStrictSidecar, validate_sidecar
from anydoc2md.scientific_budget import ResourceExceeded, ScientificBudget

FIXTURES = Path(__file__).parent / "fixtures"


def test_nested_fraction_coverage_uses_path_extents_not_stroke_padding():
    x = GlyphRun(Polynomial(("x",)), (0,), (12, 4, 18, 8))
    y = GlyphRun(Polynomial(("y",)), (1,), (12, 12, 18, 16))
    z = GlyphRun(Polynomial(("z",)), (2,), (12, 24, 18, 28))
    inner = Fraction(Bar(1, (10, 10, 20, 10), (9.5, 9.5, 20.5, 10.5)), x, y)
    outer = Fraction(Bar(2, (9, 20, 21, 20), (8.3, 19.3, 21.7, 20.7)), inner, z)
    assert inner.bbox == (10, 4, 20, 16)
    assert outer.bbox == (9, 4, 21, 28)


def _convert(tmp_path, source, reference, reconstruct):
    output = tmp_path / "output"
    assert (
        main(
            [
                "convert",
                str(source),
                "--scientific",
                "--no-images",
                *(["--reconstruct-math"] if reconstruct else []),
                "--audit-mode",
                "light",
                "--scientific-reference",
                str(reference),
                "--output-dir",
                str(output),
                "--staging-dir",
                str(tmp_path / "staging"),
            ]
        )
        == 1
    )
    assert not (output / "index.md").exists()
    return output


def _run(tmp_path, source, reference, *, reconstruct=True):
    output = _convert(tmp_path, source, reference, reconstruct)
    receipt = json.loads((output / "scientific-quality.json").read_bytes())
    assert not receipt["consumer_eligible"]
    return receipt


def _glyph(token, bbox):
    return {"kind": "glyph_run", "tokens": [token], "bbox": bbox}


def _fraction(box, numerator, denominator):
    return {
        "kind": "fraction",
        "bar_bbox": box,
        "numerator": numerator,
        "denominator": denominator,
    }


def _write_reference(tmp_path, source, tree, expected, bbox):
    path = tmp_path / "reference.json"
    path.write_text(
        json.dumps(
            {
                "contract": "scientific-source-reference-1",
                "annotation_version": 1,
                "source_sha256": file_sha256(source),
                "witnesses": [
                    {
                        "id": "authored",
                        "page": 1,
                        "bbox": bbox,
                        "expected": expected,
                        "evidence_type": "authored_structure",
                        "annotation": "Authored test PDF layout",
                        "interpretation": "Stacked division as authored",
                        "qualifiers": [],
                        "relationships": [
                            "The full rule separates the recursive operands"
                        ],
                        "structure": {
                            "contract": "scientific-fraction-reference-1",
                            "kind": "fraction",
                            "tree": tree,
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def _simple(tmp_path, style):
    path = tmp_path / "fraction.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=160, height=145)
        if style == "panel":
            page.draw_rect(page.rect, color=None, fill=(0.8, 0.9, 0.8))
        rows = [((72, 60), "x")]
        if style not in {"underline", "minus"}:
            rows.append(((72, 85), "y"))
        for position, text in rows[::-1] if style == "reverse" else rows:
            page.insert_text(position, text, fontsize=12)
        if style == "fill":
            page.draw_rect(fitz.Rect(70, 66.8, 81, 67.2), color=None, fill=(0, 0, 0))
        elif style == "fill_white":
            page.draw_rect(fitz.Rect(70, 66.8, 81, 67.2), color=None, fill=(1, 1, 1))
        elif style == "fill_stroke":
            page.draw_rect(
                fitz.Rect(70, 66.8, 81, 67.2),
                color=(0, 0, 0),
                fill=(0, 0, 0),
                width=0.2,
            )
        elif style == "minus":
            page.insert_text((81, 60), "- y", fontsize=12)
        else:
            page.draw_line(
                (70, 67),
                (81, 67),
                width=0.4,
                color=(1, 1, 1) if style == "white" else (0, 0, 0),
                stroke_opacity=0 if style == "transparent" else 1,
            )
        if style == "extra_bar":
            page.draw_line((70, 68), (81, 68), width=0.4)
        if style == "grid":
            page.draw_line((71, 40), (71, 93), width=0.4)
        if style == "overlap":
            page.insert_text((74, 61), "z", fontsize=12)
        if style == "clip":
            ref = page.get_contents()[-1]
            original = doc.xref_stream(ref)
            doc.update_stream(ref, b"q 0 0 1 1 re W n\n" + original + b"\nQ")
        if style == "too_many_bars":
            for y in range(68, 75):
                page.draw_line((70, y), (81, y), width=0.4)
        doc.save(path)
    box = [70, 66.8, 81, 67.2] if style.startswith("fill") else [70, 67, 81, 67]
    tree = _fraction(box, _glyph("x", [68, 42, 82, 65]), _glyph("y", [68, 69, 82, 90]))
    literal = "y\n\nx" if style == "reverse" else "x\n\ny"
    return path, _write_reference(tmp_path, path, tree, literal, [63, 41, 97, 93])


@pytest.mark.parametrize("style", ["stroke", "fill", "reverse", "panel"])
def test_synthetic_fraction_cli_and_forged_ownership(tmp_path, style):
    source, reference = _simple(tmp_path, style)
    quality = _run(tmp_path, source, reference)
    (check,) = quality["reference_checks"]
    assert {check[k] for k in ("mapping", "literal", "structural")} == {"PASS"}
    result = check["reconstruction"]
    assert result["expression"] == r"$\frac{x}{y}$"
    top, bottom = (1, 0) if style == "reverse" else (0, 1)
    assert result["tree"]["numerator"]["glyphs"] == [top]
    assert result["tree"]["denominator"]["glyphs"] == [bottom]
    for update in (
        lambda item: item["tree"]["bar"].update(seqno=999),
        lambda item: item["tree"]["denominator"].update(glyphs=[top]),
        lambda item: item["tree"].update(numerator=item["tree"]["denominator"]),
        lambda item: item.update(expression=r"$\frac{y}{x}$"),
        lambda item: item.update(blocks=item["blocks"][::-1]),
    ):
        altered = copy.deepcopy(quality)
        update(altered["reference_checks"][0]["reconstruction"])
        with pytest.raises(InvalidStrictSidecar):
            validate_sidecar("scientific-quality.json", altered)
    if style == "reverse":
        (staged,) = (tmp_path / "staging").rglob("index.md")
        start, end = check["output_ranges"][top]
        literal = staged.read_bytes()
        staged.write_bytes(literal[:start] + b"z" + literal[end:])
        quality["diagnostic_markdown_sha256"] = file_sha256(staged)
        with pytest.raises(ValueError, match="fraction does not match"):
            _verify_diagnostic_binding(quality, staged)


@pytest.mark.parametrize(
    "style",
    [
        "underline",
        "minus",
        "grid",
        "extra_bar",
        "overlap",
        "clip",
        "too_many_bars",
        "white",
        "fill_white",
        "transparent",
        "fill_stroke",
    ],
)
def test_fraction_cli_withholds_conflicting_source_geometry(tmp_path, style):
    source, reference = _simple(tmp_path, style)
    quality = _run(tmp_path, source, reference)
    (check,) = quality["reference_checks"]
    assert check.get("reconstruction") is None
    assert check.get("structural") != "PASS"
    if style not in {"underline", "minus", "overlap"}:
        assert check["literal"] == "PASS"


def _swap_operands(item):
    tree = item["tree"]
    top, bottom = tree["numerator"], tree["denominator"]
    for key in ("tokens", "glyphs"):
        top[key], bottom[key] = bottom[key], top[key]
    item["expression"] = r"$\frac{y}{x}$"


def test_fraction_readback_refuses_coherent_swap(tmp_path):
    source, reference = _simple(tmp_path, "stroke")
    quality = _run(tmp_path, source, reference)
    (check,) = quality["reference_checks"]
    item = check["reconstruction"]
    bar = item["tree"]["bar"]
    bar["bbox"] = tuple(bar["bbox"])
    assert fraction_source_parts(quality, check) == ("x", "y")
    _swap_operands(item)
    with pytest.raises(InvalidStrictSidecar):
        validate_sidecar("scientific-quality.json", quality)

    binding = _pin_fraction_binding(
        source,
        ExtractionOptions(
            "omit_strict",
            "scientific",
            reference,
            reconstruct=True,
        ),
    )
    (staged,) = (tmp_path / "staging").rglob("index.md")
    with pytest.raises(ValueError, match="glyph bounds"):
        _verify_diagnostic_binding(quality, staged, binding)
    # Even jointly forged glyph boxes cannot substitute for the parent's annotation.
    item["glyph_bounds"].reverse()
    assert fraction_source_parts(quality, check) == ("x", "y")
    with pytest.raises(ValueError, match="pinned source annotation"):
        _verify_diagnostic_binding(quality, staged, binding)


def test_cli_withholds_worker_receipt_that_disagrees_with_pinned_annotation(
    tmp_path, monkeypatch
):
    source, reference = _simple(tmp_path, "stroke")
    run = isolated_conversion.run_full_tournament

    def tampered(*args, **kwargs):
        result = run(*args, **kwargs)
        (adapter,) = result.adapter_results
        path = adapter.staging_dir / "scientific-quality.json"
        receipt = json.loads(path.read_bytes())
        (check,) = receipt["reference_checks"]
        item = check["reconstruction"]
        _swap_operands(item)
        item["glyph_bounds"].reverse()
        validate_sidecar("scientific-quality.json", receipt)
        path.write_text(json.dumps(receipt), encoding="utf-8")
        return result

    monkeypatch.setattr(isolated_conversion, "run_full_tournament", tampered)
    out = _convert(tmp_path, source, reference, True)
    payload = json.loads((out / "anydoc2md-result.json").read_bytes())
    assert not payload["diagnostic_completed"]
    assert "pinned source annotation" in payload["output_validation_error"]
    assert not (out / "scientific-quality.json").exists()
    assert not (out / "index.md").exists()


def test_fraction_verifies_without_emitting_reconstruction(tmp_path):
    source, reference = _simple(tmp_path, "stroke")
    quality = _run(tmp_path, source, reference, reconstruct=False)
    (check,) = quality["reference_checks"]
    assert {check[key] for key in ("status", "mapping", "literal", "structural")} == {
        "PASS"
    }
    assert "reconstruction" not in check
    assert not quality["receipt_math_emitted"]


@pytest.mark.parametrize("defect", ["escaped_ink", "glyph_free"])
def test_fraction_withholds_invalid_geometry_before_readback(tmp_path, defect):
    source, reference = _simple(tmp_path, "stroke")
    witnesses, _ = load_references(reference, file_sha256(source))
    geometry = next(iter_geometry(source))
    content, blocks = _protected_page(geometry, 0)
    if defect == "escaped_ink":
        glyph = blocks[0]["glyphs"][0]
        glyph["bbox"] = (62, *glyph["bbox"][1:])
    else:
        blocks[0]["glyphs"].clear()
    check = compare_witness(witnesses[0], blocks, content, geometry=geometry)
    assert check["literal"] == "PASS" and check["structural"] == "NOT VERIFIED"
    assert check["reconstruction"] is None


@pytest.mark.parametrize(
    "shape", ["verified", "nested_denominator", "wrong_reference", "ambiguous"]
)
def test_recursive_fraction_requires_unambiguous_annotated_nesting(tmp_path, shape):
    source = tmp_path / "nested.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=160, height=145)
        for text, y in (("x", 50), ("y", 72), ("z", 95)):
            page.insert_text((72, y), text, fontsize=10)
        narrow, wide = (71, 78), (68.5, 81)
        upper_span = wide if shape in {"ambiguous", "nested_denominator"} else narrow
        lower_span = narrow if shape == "nested_denominator" else wide
        page.draw_line((upper_span[0], 58), (upper_span[1], 58), width=0.4)
        page.draw_line((lower_span[0], 80), (lower_span[1], 80), width=0.4)
        doc.save(source)
    x = _glyph("x", [69, 37, 80, 54])
    y = _glyph("y", [69, 58, 80, 76])
    z = _glyph("z", [69, 80, 80, 99])
    upper, lower = (
        [upper_span[0], 58, upper_span[1], 58],
        [lower_span[0], 80, lower_span[1], 80],
    )
    tree = (
        _fraction(upper, x, _fraction(lower, y, z))
        if shape in {"wrong_reference", "nested_denominator"}
        else (_fraction(lower, _fraction(upper, x, y), z))
    )
    reference = _write_reference(
        tmp_path, source, tree, "x\n\ny\n\nz", [65, 35, 85, 101]
    )
    quality = _run(tmp_path, source, reference)
    (check,) = quality["reference_checks"]
    assert check["literal"] == "PASS"
    if shape in {"verified", "nested_denominator"}:
        assert check["structural"] == "PASS"
        expected = (
            r"$\frac{\frac{x}{y}}{z}$"
            if shape == "verified"
            else r"$\frac{x}{\frac{y}{z}}$"
        )
        assert check["reconstruction"]["expression"] == expected
    else:
        assert check["structural"] == (
            "FAIL" if shape == "wrong_reference" else "NOT VERIFIED"
        )
        assert check["reconstruction"] is None


def test_fraction_rejects_overlapping_annotations_and_obeys_page_budget(tmp_path):
    source, reference = _simple(tmp_path, "stroke")
    data = json.loads(reference.read_bytes())
    data["witnesses"].append(dict(data["witnesses"][0], id="duplicate"))
    reference.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="Overlapping"):
        load_references(reference, file_sha256(source))
    data["witnesses"].pop()
    reference.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ResourceExceeded, match="complexity"):
        write_diagnostic(
            source,
            tmp_path,
            ExtractionOptions(
                "omit_strict",
                "scientific",
                reference,
                budget=ScientificBudget(page_items=1),
                reconstruct=True,
            ),
        )
    assert not (tmp_path / "scientific-quality.json").exists()


def test_actual_siyavula_page_42_fraction_preserves_literal_and_bar(tmp_path):
    supplied = os.environ.get("ADTM_SIYAVULA_DEVELOPMENT_PDF")
    if not supplied:
        pytest.skip(
            "Set ADTM_SIYAVULA_DEVELOPMENT_PDF to the sealed eight-page development PDF"
        )
    source = Path(supplied)
    reference = FIXTURES / "siyavula-page-42-fraction.json"
    assert file_sha256(source) == json.loads(reference.read_bytes())["source_sha256"]
    quality = _run(tmp_path, source, reference)
    (check,) = quality["reference_checks"]
    assert {check[k] for k in ("mapping", "literal", "structural")} == {"PASS"}
    repair = check["reconstruction"]
    assert repair["expression"] == r"$\frac{x^{2} + 3x}{x + 3}$"
    assert repair["tree"]["bar"]["seqno"] == 38
    assert repair["tree"]["numerator"]["glyphs"] == [0, 1, 2, 3, 4]
    assert repair["tree"]["denominator"]["glyphs"] == [5, 6, 7]
    assert len(repair["blocks"]) == 2
