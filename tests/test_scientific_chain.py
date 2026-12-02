"""Producing-path and ambiguity controls for composed expression sequences."""

import copy
import json

import fitz
import pytest

from anydoc2md import isolated_conversion
from anydoc2md.cli import main
from anydoc2md.output_qa.scientific_chain import parse_chain
from anydoc2md.output_qa.strict_sidecars import validate_sidecar

from .test_scientific_fraction import _glyph, _run, _write_reference

_CONTRACT = "scientific-chain-reference-1"
_REGION = (8, 10, 48, 43)


def _fixture(tmp_path, defect=None):
    source = tmp_path / "chain.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=150, height=90)
        for x, top, bottom in [(12, "a", "b"), (37, "c", "d")]:
            page.insert_text((x, 24), top, fontsize=10)
            page.draw_line((x - 1, 30), (x + 7, 30), width=.4)
            page.insert_text((x, 40), bottom, fontsize=10)
        page.insert_text((24, 33), "=", fontsize=10)
        if defect == "bar":
            page.draw_line((11, 31), (19, 31), width=.4)
        elif defect == "cancellation":
            page.draw_line((10, 43), (20, 34), width=.4)
        doc.save(source)
    operands = [
        {
            "kind": "fraction", "bar_bbox": [x - 1, 30, x + 7, 30],
            "numerator": _glyph(top, [x - 1, 12, x + 7, 28]),
            "denominator": _glyph(bottom, [x - 1, 29, x + 7, 43]),
        }
        for x, top, bottom in [(12, "a", "b"), (37, "c", "d")]
    ]
    reference = _write_reference(
        tmp_path, source,
        {"kind": "chain", "operands": operands, "relations": ["="], "breaks": [], "condition": None},
        "abcd=", _REGION,
    )
    data = json.loads(reference.read_bytes())
    data["witnesses"][0]["structure"].update(kind="chain", contract=_CONTRACT)
    reference.write_text(json.dumps(data), encoding="utf-8")
    return source, reference


@pytest.mark.parametrize("defect", [None, "bar", "cancellation"])
def test_two_spatial_operands_through_cli(tmp_path, defect):
    source, reference = _fixture(tmp_path, defect)
    quality = _run(tmp_path, source, reference)
    (row,) = quality["reference_checks"]
    assert row["literal"] == "PASS"
    if defect:
        assert row["structural"] == "NOT VERIFIED"
        assert row["reconstruction"] is None
        dots = [r for r in quality["regions"] if r["id"].startswith("p1/draw")]
        assert len(dots) == 3  # ambiguous/cancellation paint was retained, not dropped
        return
    assert row["structural"] == "PASS"
    assert row["reconstruction"]["expression"] == r"$\frac{a}{b} = \frac{c}{d}$"
    for attack in ("shared_glyph", "shared_rule", "wrong_relation"):
        edited = copy.deepcopy(quality)
        tree = edited["reference_checks"][0]["reconstruction"]["tree"]
        if attack == "shared_glyph":
            tree["operands"][1]["numerator"] = tree["operands"][0]["numerator"]
        elif attack == "shared_rule":
            tree["operands"][1]["bar"] = tree["operands"][0]["bar"]
        else:
            tree["relations"][0]["symbol"] = "<"
        with pytest.raises(ValueError):
            validate_sidecar("scientific-quality.json", edited)


def _mark(i, text, x, y):
    return {
        "id": [i, 0, 0, 0], "text": text, "bbox": (x, y - 8, x + 4, y + 2),
        "origin": (x, y), "size": 10, "direction": (1., 0.),
        "visibility": "visible", "paint_seqnos": [0],
    }


@pytest.mark.parametrize("defect", [None, "misaligned", "shared", "overlap", "detached_overlay"])
def test_sequence_requires_unique_reading_order(defect):
    glyphs = [_mark(i, ch, x, y) for i, (ch, x, y) in enumerate([
        ("a", 10, 20), ("<", 20, 20), ("b", 30, 20), ("=", 20, 37), ("c", 30, 37),
    ])]
    if defect == "misaligned":
        glyphs[3] = _mark(3, "=", 24, 37)
    elif defect == "shared":
        glyphs[4]["id"] = glyphs[2]["id"]
    elif defect == "overlap":
        glyphs[2] = _mark(2, "b", 22, 20)
    elif defect == "detached_overlay":
        glyphs.insert(3, _mark(5, "\u0338", 19, 37))
    parsed = parse_chain(glyphs, {"drawings": [], "visual_paint": []}, (5, 5, 50, 48))
    if defect is None:
        assert parsed.latex == "a < b = c"
        assert parsed.breaks == (1,)
    else:
        assert parsed is None


def test_sequence_remaps_nested_spatial_owners():
    from .test_scientific_radical import _bar, _glyph as spatial_glyph

    glyphs = [
        spatial_glyph("z", (30, 27, 35, 36), 32),
        spatial_glyph("\u221a", (2, 16, 12, 20), 17),
        spatial_glyph("x", (12, 21, 18, 27), 26),
        spatial_glyph("=", (22, 27, 27, 36), 32),
        spatial_glyph("y", (8, 34, 14, 40), 39),
    ]
    glyphs = [g | {"id": [i, 0, 0, 0], "paint_seqnos": [0]} for i, g in enumerate(glyphs)]
    drawings = [_bar(1, 12, 18, 17), _bar(2, 1, 20, 31)]
    parsed = parse_chain(glyphs, {"drawings": drawings, "visual_paint": []}, (0, 0, 50, 45))
    assert parsed is not None and parsed.latex == r"\frac{\sqrt{x}}{y} = z"
    tree = parsed.evidence()
    assert tree["operands"][0]["numerator"]["sign"] == 1
    assert tree["operands"][0]["numerator"]["radicand"]["glyphs"] == (2,)
    assert tree["relations"][0]["glyphs"] == (3,)
    assert tree["operands"][1]["glyphs"] == (0,)


def test_overlapping_chain_witnesses_are_refused(tmp_path):
    from anydoc2md.output_qa.scientific_reference import parse_references

    _, reference = _fixture(tmp_path)
    data = json.loads(reference.read_bytes())
    data["witnesses"].append(data["witnesses"][0] | {"id": "overlap"})
    with pytest.raises(ValueError, match="Overlapping spatial witness regions"):
        parse_references(json.dumps(data).encode(), data["source_sha256"])


def test_cli_required_native_binding_refuses_before_staging(tmp_path, monkeypatch, capsys):
    source, reference = _fixture(tmp_path)
    monkeypatch.setenv("ADTM_REQUIRE_NATIVE_OUTLINE", "1")
    monkeypatch.setattr(isolated_conversion, "outline_binding_supported", lambda: False)
    destination = tmp_path / "output"
    assert main([
        "convert", str(source), "--scientific", "--no-images",
        "--scientific-reference", str(reference), "--output-dir", str(destination),
    ]) == 2
    assert "Unqualified PyMuPDF binding" in capsys.readouterr().err
    assert not destination.exists()
