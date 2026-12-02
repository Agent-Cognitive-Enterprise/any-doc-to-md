import json
import os
from pathlib import Path

import fitz
import pytest

from anydoc2md.cli import main
from anydoc2md.format_converters._pdf_scientific import _protected_page
from anydoc2md.format_converters._pdf_scientific_geometry import (
    GeometrySelection,
    file_sha256,
    iter_geometry,
)
from anydoc2md.output_qa.scientific_polynomial import compose, parse_expression, parse_glyphs
from anydoc2md.output_qa.scientific_structure import check_structure, load_structure

REFERENCE = Path(__file__).parent / "fixtures" / "siyavula-page-41-polynomial.json"


def _glyphs(power_y=76, conflicting=False):
    letters = "4t2+p"
    positions = [(20, 80), (25, 80), (29, power_y), (35, 80), (42, 80)]
    result = [
        {"id": [0, 0, 1, i], "text": c, "origin": (x, y), "bbox": (x, y - 5, x + 4, y + 2),
         "direction": (1.0, 0.0), "size": 7 if i == 2 else 10, "visibility": "visible"}
        for i, (c, (x, y)) in enumerate(zip(letters, positions))
    ]
    if conflicting:
        result[2]["visibility"] = "conflicting"
    return result


def test_polynomial_spatial_and_reference_checks():
    glyphs = _glyphs()
    parsed = parse_glyphs(glyphs)
    assert parsed.expression == "$4t^{2} + p$"
    assert parsed.owners == ((1, 2),)
    assert parse_expression(parsed.expression) == parsed
    witness = load_structure({
        "contract": "scientific-structure-reference-1", "kind": "polynomial",
        "glyphs": list("4t2+p"), "operands": ["4", "t^{2}", "+", "p"],
    })
    assert check_structure(witness, [{"glyphs": glyphs}]) == "PASS"
    glyphs[-1]["text"] = "q"
    assert check_structure(witness, [{"glyphs": glyphs}]) == "FAIL"


@pytest.mark.parametrize("glyphs", [_glyphs(power_y=80), _glyphs(conflicting=True)])
def test_polynomial_does_not_guess_power_ownership(glyphs):
    assert parse_glyphs(glyphs) is None


@pytest.mark.parametrize("value", ["$4t2 + p$", "$4t^{2} +$", "$4(t^{2} + p$", "$4t^{2} \\times p$"])
def test_polynomial_grammar_refuses_unwitnessed_structure(value):
    assert parse_expression(value) is None


@pytest.mark.parametrize(("tokens", "text"), [
    (("+", "x"), "$+x$"), (("-", "3"), "$-3$"),
    (("(", "-", "x", ")"), "$(-x)$"),
    (("=", "-", "x", "+", "3"), "$= -x + 3$"),
])
def test_polynomial_unary_sign_round_trips(tokens, text):
    poly = compose(tokens)
    assert poly.expression == text
    assert parse_expression(text) == poly


@pytest.mark.parametrize("value", ["$-$", "$--x$", "$(-)$", "$x + -y$", "$- x$"])
def test_polynomial_unary_sign_refuses_doubled_dangling_or_noncanonical(value):
    assert parse_expression(value) is None


@pytest.mark.parametrize("overpaint", [False, True])
def test_form_does_not_clear_later_or_overpainted_glyphs(tmp_path, overpaint):
    with fitz.open() as source, fitz.open() as doc:
        source.new_page(width=100, height=100).insert_text((15, 20), "Form")
        page = doc.new_page(width=200, height=150)
        page.insert_text((20, 40), "Before")
        page.show_pdf_page(fitz.Rect(110, 90, 160, 140), source, 0)
        if overpaint:
            page.draw_rect(fitz.Rect(15, 25, 105, 47), color=None, fill=(0, 0, 0))
        page.insert_text((20, 70), "After")
        path = tmp_path / "forms.pdf"
        doc.save(path)
    row = next(iter_geometry(path, selection=GeometrySelection(certify_prefix=True)))
    blocks = {b["source_literal"]: b for b in _protected_page(row, 0)[1]}
    assert {g["visibility"] for g in blocks["Before"]["glyphs"]} == (
        {"uncertain"} if overpaint else {"visible"}
    )
    assert {g["visibility"] for g in blocks["After"]["glyphs"]} == {"uncertain"}


@pytest.mark.parametrize("raised", [True, False])
def test_pdf_polynomial_structure_survives_the_cli_only_with_raised_glyph(tmp_path, raised):
    source, reference = tmp_path / "product.pdf", tmp_path / "reference.json"
    with fitz.open() as doc:
        page = doc.new_page()
        if raised:
            page.insert_text((72, 75), "4t", fontsize=12)
            page.insert_text((82, 71), "2", fontsize=8)
            page.insert_text((86.7, 75), "+p", fontsize=12)
        else:
            page.insert_text((72, 75), "4t2+p", fontsize=12)
        doc.save(source)
    reference.write_text(json.dumps({
        "contract": "scientific-source-reference-1", "annotation_version": 1,
        "source_sha256": file_sha256(source),
        "witnesses": [{
            "id": "authored-polynomial", "page": 1, "bbox": [70, 50, 115, 90],
            "expected": "4t2+p", "evidence_type": "authored_structure",
            "annotation": "Independent authored power and addition control",
            "interpretation": "Four times t squared plus p",
            "qualifiers": [], "relationships": ["The 2 belongs to t"],
            "structure": {
                "contract": "scientific-structure-reference-1", "kind": "polynomial",
                "glyphs": list("4t2+p"), "operands": ["4", "t^{2}", "+", "p"],
            },
        }],
    }), encoding="utf-8")
    out = tmp_path / "out"
    assert main([
        "convert", str(source), "--no-images", "--scientific", "--reconstruct-math",
        "--scientific-reference", str(reference), "--audit-mode", "light", "--output-dir", str(out),
        "--staging-dir", str(tmp_path / "stage"),
    ]) == 1
    receipt = json.loads((out / "scientific-quality.json").read_bytes())
    check, = receipt["reference_checks"]
    assert check["mapping"] == check["literal"] == "PASS"
    if raised:
        assert check["structural"] == "PASS"
        assert check["reconstruction"]["expression"] == "$4t^{2} + p$"
        assert check["reconstruction"]["power_owners"] == [[1, 2]]
    else:
        assert check["structural"] == "NOT VERIFIED" and check["reconstruction"] is None
    assert not receipt["consumer_eligible"] and not (out / "index.md").exists()


def test_actual_siyavula_polynomial_is_receipt_only(tmp_path):
    supplied = os.environ.get("ADTM_SIYAVULA_DEVELOPMENT_PDF")
    if not supplied:
        pytest.skip("Set ADTM_SIYAVULA_DEVELOPMENT_PDF to the sealed eight-page development PDF")
    source = Path(supplied)
    assert file_sha256(source) == json.loads(REFERENCE.read_text())["source_sha256"]
    out = tmp_path / "result"
    assert main([
        "convert", str(source), "--no-images", "--scientific", "--reconstruct-math",
        "--scientific-reference", str(REFERENCE), "--audit-mode", "light", "--output-dir", str(out),
        "--staging-dir", str(tmp_path / "stage"),
    ]) == 1
    receipt = json.loads((out / "scientific-quality.json").read_bytes())
    check, = receipt["reference_checks"]
    assert {check[k] for k in ("mapping", "literal", "structural")} == {"PASS"}
    result = check["reconstruction"]
    assert result["expression"] == "$= (2t + 5p)(4t^{2} - 10tp + 25p^{2})$"
    assert result["power_owners"] == [[10, 11], [20, 21]]
    assert [(result["glyph_ids"][a], result["glyph_ids"][b]) for a, b in result["power_owners"]] == [
        ([2, 2, 1, 0], [2, 2, 2, 0]), ([2, 2, 8, 0], [2, 2, 9, 0]),
    ]
    assert not receipt["consumer_eligible"] and not (out / "index.md").exists()
    from anydoc2md.output_qa.strict_sidecars import InvalidStrictSidecar, validate_sidecar
    result["power_owners"][0][0] = 9
    with pytest.raises(InvalidStrictSidecar):
        validate_sidecar("scientific-quality.json", receipt)
