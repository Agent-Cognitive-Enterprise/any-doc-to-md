"""Retained radical witness and bounded spatial composition controls."""

import copy
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
import fitz

from anydoc2md import isolated_conversion
from anydoc2md.format_converters._pdf_glyph_outlines import outline_binding_supported
from anydoc2md.format_converters._pdf_scientific import _protected_page
from anydoc2md.format_converters._pdf_scientific_geometry import (
    file_sha256,
    iter_geometry,
)
from anydoc2md.output_qa.scientific_fraction import parse_spatial
from anydoc2md.output_qa.scientific_fraction_evidence import (
    check_spatial,
)
from anydoc2md.output_qa.scientific_spatial_receipt import fraction_source_parts
from anydoc2md.output_qa.scientific_radical import ROOT
from anydoc2md.output_qa.scientific_structure import load_structure
from anydoc2md.output_qa.strict_sidecars import validate_sidecar

from .test_scientific_fraction import (
    _convert,
    _glyph as annotated_glyph,
    _run,
    _write_reference,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _glyph(text, box, baseline, size=10):
    glyph = {
        "text": text,
        "bbox": box,
        "origin": (box[0], baseline),
        "size": size,
        "direction": (1.0, 0.0),
        "visibility": "visible",
    }
    return glyph | {"outline_bbox": box} if text == "\u221a" else glyph


def _bar(seq, x0, x1, y):
    return {
        "seqno": seq,
        "bbox": (x0, y, x1, y),
        "width": 0.4,
        "type": "s",
        "items": [("l", (x0, y), (x1, y))],
        "bar_paint": True,
    }


def _parse(glyphs, bars):
    return parse_spatial(
        [g | {"id": (i, 0, 0, 0)} for i, g in enumerate(glyphs)],
        {"drawings": bars, "visual_paint": []},
        (0, 0, 100, 100),
    )


@pytest.mark.parametrize("em", [10, 20])
@pytest.mark.parametrize(("overlap", "passes"), [(0.03, True), (0.039, True), (0.041, False)])
def test_join_side_operand_metric_overlap_is_bounded(em, overlap, passes):
    glyphs = [
        _glyph(ROOT, (2, 16, 12, 20), 17, size=em),
        _glyph("x", (12 - em * overlap, 21, 18, 27), 26),
    ]
    node = _parse(glyphs, [_bar(1, 12, 18, 17)])
    assert (node is not None) == passes


def test_outline_claim_does_not_override_invisible_sign():
    sign = _glyph(ROOT, (2, 16, 12, 20), 17)
    sign.update(visibility="invisible", outline_evidence={"vinculum_seqno": 1})
    glyphs = [sign, _glyph("x", (12, 21, 18, 27), 26)]
    assert _parse(glyphs, [_bar(1, 12, 18, 17)]) is None


@pytest.mark.parametrize(
    ("shape", "expected"),
    [
        ("square", r"\sqrt{x}"),
        ("indexed", r"\sqrt[3]{x}"),
        ("nested", r"\sqrt{\sqrt{x}}"),
        ("fraction_inside", r"\sqrt{\frac{x}{y}}"),
        ("fraction_outside", r"\frac{\sqrt{x}}{y}"),
    ],
)
def test_recursive_radical_composition(shape, expected):
    sign = _glyph("\u221a", (2, 16, 12, 20), 17)
    index = _glyph("3", (4, 14, 7, 19), 17, size=5)
    bar = _bar(1, 12, 18, 17)
    x = _glyph("x", (12, 21, 18, 27), 26)
    y = _glyph("y", (12, 34, 18, 40), 39)
    glyphs, bars = [sign, x], [bar]
    if shape == "indexed":
        glyphs.insert(0, index)
    elif shape == "nested":
        glyphs = [
            _glyph("\u221a", (0.5, 5, 12, 9), 5),
            _glyph("\u221a", (12, 16, 22, 20), 17),
            _glyph("x", (22, 21, 28, 27), 26),
        ]
        bars = [_bar(2, 12, 28, 5), _bar(1, 22, 28, 17)]
    elif shape == "fraction_inside":
        glyphs.append(y)
        bars.append(_bar(2, 12, 18, 31))
    elif shape == "fraction_outside":
        glyphs.append(_glyph("y", (8, 34, 14, 40), 39))
        bars.append(_bar(2, 1, 20, 31))
    result = _parse(glyphs, bars)
    assert result is not None and result.latex == expected


@pytest.mark.parametrize(
    "defect",
    [
        "short",
        "disconnected",
        "unrelated_rule",
        "overlap",
        "adjacent",
        "overpaint",
        "metric_only",
        "ambiguous_index",
    ],
)
def test_radical_scope_is_not_guessed(defect):
    glyphs = [_glyph("\u221a", (2, 16, 12, 20), 17), _glyph("x", (12, 21, 18, 27), 26)]
    bars = [_bar(1, 12, 18, 17)]
    if defect == "short":
        glyphs.append(_glyph("y", (18, 21, 24, 27), 26))
    elif defect == "disconnected":
        bars[0] = _bar(1, 15, 18, 17)
    elif defect == "unrelated_rule":
        bars.append(_bar(2, 12, 18, 19))
    elif defect == "overlap":
        glyphs.append(_glyph("y", (13, 21, 19, 27), 26))
    elif defect == "adjacent":
        glyphs.extend(
            [_glyph("\u221a", (20, 10, 30, 20), 17), _glyph("z", (30, 21, 36, 27), 26)]
        )
        bars.append(_bar(2, 30, 36, 17))
    elif defect == "overpaint":
        glyphs[0]["visibility"] = "uncertain"
    elif defect == "metric_only":
        glyphs[0].pop("outline_bbox")
    else:
        glyphs.extend(
            [
                _glyph("3", (3, 14, 6, 19), 17, size=5),
                _glyph("2", (7, 14, 10, 19), 17, size=5),
            ]
        )
    assert _parse(glyphs, bars) is None


@pytest.fixture
def retained():
    source = os.environ.get("ADTM_SIYAVULA_DEVELOPMENT_PDF")
    if source is None:
        if os.environ.get("ADTM_REQUIRE_NATIVE_OUTLINE") == "1":
            pytest.fail("Scientific qualification requires ADTM_SIYAVULA_DEVELOPMENT_PDF")
        pytest.skip("Set ADTM_SIYAVULA_DEVELOPMENT_PDF to the sealed development PDF")
    assert os.environ.get("ADTM_REQUIRE_NATIVE_OUTLINE") == "1", (
        "Retained qualification requires ADTM_REQUIRE_NATIVE_OUTLINE=1"
    )
    source = Path(source)
    reference = FIXTURES / "siyavula-page-40-radicals.json"
    assert file_sha256(source) == json.loads(reference.read_bytes())["source_sha256"]
    return source, reference


def test_retained_page_40_radical_witnesses_cli(tmp_path, retained):
    assert outline_binding_supported(), f"Unqualified PyMuPDF binding {fitz.VersionBind}"
    source, reference = retained
    combined = json.loads(reference.read_bytes())
    for name in ("siyavula-page-41-polynomial.json", "siyavula-page-42-fraction.json",
                 "siyavula-page-42-chain.json"):
        combined["witnesses"].extend(
            json.loads((FIXTURES / name).read_bytes())["witnesses"]
        )
    path = tmp_path / "combined.json"
    path.write_text(json.dumps(combined), encoding="utf-8")
    quality = _run(tmp_path, source, path)
    checks = quality["reference_checks"]
    assert quality["pymupdf"] == fitz.VersionBind
    assert len(checks) == 7
    for check, body, paint, font_xref, gid in zip(
        checks[:4], ("y^{3}", "27", "8t^{3}", "125p^{3}"), (7, 9, 19, 21),
        (71, 95, 95, 71), (16, 25, 25, 16), strict=True,
    ):
        assert check["mapping"] == check["literal"] == check["structural"] == "PASS"
        item = check["reconstruction"]
        assert item["expression"] == r"$\sqrt[3]{" + body + "}$"
        native = item["tree"]["outline"]
        assert (native["font_xref"], native["glyph_id"], native["paint_seqno"]) == (font_xref, gid, paint)
        assert native["vinculum_seqno"] == paint + 1
    assert [check["reconstruction"]["kind"] for check in checks[4:]] == [
        "polynomial",
        "fraction",
        "chain",
    ]
    assert all(c["mapping"] == c["literal"] == c["structural"] == "PASS" for c in checks)
    chain = checks[-1]["reconstruction"]
    assert chain["expression"] == (
        r"$\frac{x^{2} + 3x}{x + 3} = \frac{x(x + 3)}{x + 3} = x\quad (x \ne -3)$"
    )
    assert chain["tree"]["breaks"] == [1]
    assert len(chain["tree"]["condition"]["relations"][0]["glyphs"]) == 2


def _native_root(tmp_path, rule_x0=34.4):
    source = tmp_path / "native.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=120, height=100)
        page.draw_rect(page.rect, color=None, fill=(0.8, 0.9, 0.8))
        page.insert_text((17, 39), "3", fontsize=6)
        page.insert_text((20, 50), "\u221a", fontname="china-s", fontsize=12)
        page.draw_line((rule_x0, 37), (41, 37), width=0.4)
        page.insert_text((35.6, 49), "x", fontsize=9)
        doc.save(source)
    tree = {
        "kind": "radical",
        "degree": "3",
        "bar_bbox": [rule_x0, 37, 41, 37],
        "sign_bbox": [22.4, 40, 29.4, 50.1],
        "index_bbox": [15, 32, 22, 41],
        "radicand": annotated_glyph("x", [34, 42, 42, 51]),
    }
    path = _write_reference(tmp_path, source, tree, "3\u221ax", [11, 32, 43, 56])
    ref = json.loads(path.read_bytes())
    ref["witnesses"][0]["structure"].update(
        contract="scientific-radical-reference-1", kind="radical"
    )
    path.write_text(json.dumps(ref), encoding="utf-8")
    return source, path


def test_native_pdf_refuses_detached_rule_despite_padded_paint_bounds(tmp_path):
    # The rule starts 0.25 pt right of the padded paint box, so it does not
    # overpaint the sign and visibility cannot mask the outline gate. The
    # rendered sign ink ends near x=29.3, so this rule is visibly detached.
    source, reference = _native_root(tmp_path, rule_x0=34.7)
    # Reuse the old permissive envelope; a tighter annotation alone
    # would also reject this padded box and mask a runtime regression.
    legacy = json.loads(reference.read_bytes())
    legacy["witnesses"][0]["structure"]["tree"]["sign_bbox"] = [11, 35, 35, 55]
    reference.write_text(json.dumps(legacy), encoding="utf-8")
    geometry = next(iter_geometry(source))
    _, blocks = _protected_page(geometry, 0)
    (sign,) = [g for block in blocks for g in block["glyphs"] if g["text"] == "\u221a"]
    assert sign["bbox"][2] > 34 and "outline_bbox" not in sign
    assert sign["visibility"] == "visible"
    glyphs = [g for block in blocks for g in block["glyphs"]]
    region = legacy["witnesses"][0]["bbox"]
    assert parse_spatial(glyphs, geometry, region) is None
    # Counterfactual: treating the padded box as an outline would accept
    # the detached rule, so the missing outline is the only refusal here.
    padded = [
        g | {"outline_bbox": g["bbox"]} if g["text"] == "\u221a" else g
        for g in glyphs
    ]
    assert parse_spatial(padded, geometry, region).latex == r"\sqrt[3]{x}"
    quality = _run(tmp_path, source, reference)
    (check,) = quality["reference_checks"]
    assert check["mapping"] == check["literal"] == "PASS"
    assert check["structural"] == "NOT VERIFIED"
    assert check["reason"] == "radical_structure_unresolved"
    assert check["reconstruction"] is None


def test_outline_not_padded_bbox_controls_contact():
    sign = _glyph("\u221a", (12.30, 36.48, 34.45, 54.19), 50, size=12)
    sign["outline_bbox"] = (22.5, 40.1, 29.3, 50)
    glyphs = [sign, _glyph("x", (34.75, 43.28, 40.86, 50), 49, size=9)]
    assert _parse(glyphs, [_bar(3, 34.4, 41, 37)]) is None


def _outline_model(index_bbox):
    source = "a" * 64
    region = [1, 10, 30, 35]
    glyphs = [
        _glyph("3", (4, 14, 7, 19), 17, size=5),
        _glyph("\u221a", (2, 16, 12, 20), 17),
        _glyph("x", (12, 21, 18, 27), 26),
    ]
    ranges = [[0, 1], [1, 4], [4, 5]]
    glyphs = [
        g | {"id": [0, 0, 0, i], "output_range": ranges[i]}
        for i, g in enumerate(glyphs)
    ]
    bar = _bar(1, 12, 18, 17)
    structure = load_structure(
        {
            "contract": "scientific-radical-reference-1",
            "kind": "radical",
            "tree": {
                "kind": "radical",
                "bar_bbox": list(bar["bbox"]),
                "degree": "3",
                "sign_bbox": [2, 16, 12, 20],
                "index_bbox": index_bbox,
                "radicand": annotated_glyph("x", [12, 21, 18, 27]),
            },
        }
    )
    witness = SimpleNamespace(page=1, bbox=region, structure=structure)
    return check_spatial(
        witness,
        [{"glyphs": glyphs, "source_sha256": source}],
        {"rotation": 0, "source_sha256": source, "drawings": [bar], "visual_paint": []},
        "PASS",
    )


def test_outline_model_index_binding_and_receipt_readback():
    assert _outline_model([8, 14, 11, 19]) == ("FAIL", None)
    status, item = _outline_model([3, 13, 8, 20])
    assert status == "PASS"
    check = dict.fromkeys(("status", "mapping", "literal", "structural"), "PASS")
    check.update(
        page=1,
        bbox=[1, 10, 30, 35],
        output_ranges=item["glyph_ranges"],
        reconstruction=item,
    )
    quality = {
        "source_sha256": item["source_sha256"],
        "regions": [
            {
                "id": "p1/draw1",
                "page": 1,
                "bbox": [12, 17, 18, 17],
                "reasons": ["horizontal_stroke_candidate"],
            }
        ],
    }
    quality, check = json.loads(json.dumps([quality, check]))
    item = check["reconstruction"]
    assert item["expression"] == r"$\sqrt[3]{x}$"
    assert item["glyph_ranges"] == check["output_ranges"]
    assert "blocks" not in item
    for change in ("reused", "missing_degree", "index_position", "child_above"):
        forged = copy.deepcopy(check)
        obj = forged["reconstruction"]
        tree = obj["tree"]
        if change == "reused":
            tree["sign"] = 0
        elif change == "missing_degree":
            tree["degree"] = None
        elif change == "index_position":
            obj["glyph_bounds"][0] = [33.5, 33, 35, 40]
        else:
            tree["radicand"]["bbox"] = obj["glyph_bounds"][2] = [35, 33, 41, 36]
        with pytest.raises(ValueError):
            fraction_source_parts(quality, forged)


def test_radical_and_fraction_contracts_are_not_interchangeable(tmp_path):
    _, reference = _native_root(tmp_path)
    value = json.loads(reference.read_bytes())
    structure = value["witnesses"][0]["structure"]
    for changes in (
        {"contract": "scientific-fraction-reference-1"},
        {"kind": "fraction", "contract": "scientific-fraction-reference-1"},
        {"tree": {"kind": "glyph_run", "tokens": ["x"], "bbox": [0, 0, 1, 1]}},
    ):
        with pytest.raises(ValueError, match="structural reference"):
            load_structure(structure | changes)


def test_glyph_ranges_preserve_utf8_spaces_and_newline_offsets():
    block = {
        "bbox": (0, 0, 30, 40),
        "lines": [
            {
                "dir": (1, 0),
                "spans": [
                    {
                        "size": 10,
                        "flags": 0,
                        "chars": [
                            {
                                "c": c,
                                "bbox": (0, 0, 1, 1),
                                "origin": (0, 0),
                                "visibility": "visible",
                                "paint_seqnos": [],
                            }
                            for c in line
                        ],
                    }
                ],
            }
            for line in ("a \u221a", " x")
        ],
    }
    content, (row,) = _protected_page(
        {"page": 1, "source_sha256": "0" * 64, "blocks": [block]}, 7
    )
    glyphs = row["glyphs"]
    assert [g["output_range"] for g in glyphs] == [(11, 12), (13, 16), (18, 19)]
    assert [
        content[a - 7 : b - 7].decode("utf-8")
        for a, b in (g["output_range"] for g in glyphs)
    ] == ["a", "\u221a", "x"]


def test_radical_only_receipt_cannot_bypass_replay(tmp_path, monkeypatch):
    source, reference = _native_root(tmp_path)
    run = isolated_conversion.run_full_tournament

    def tamper(*args, **kwargs):
        result = run(*args, **kwargs)
        path = result.adapter_results[0].staging_dir / "scientific-quality.json"
        receipt = json.loads(path.read_bytes())
        assert not receipt["receipt_math_emitted"]
        (check,) = receipt["reference_checks"]
        assert check["structural"] == "NOT VERIFIED"
        check.update(
            status="PASS", structural="PASS", reason="independent_region_text_match"
        )
        validate_sidecar("scientific-quality.json", receipt)
        path.write_text(json.dumps(receipt), encoding="utf-8")
        return result

    monkeypatch.setattr(isolated_conversion, "run_full_tournament", tamper)
    out = _convert(tmp_path, source, reference, True)
    report = json.loads((out / "anydoc2md-result.json").read_bytes())
    assert "geometry replay disagrees" in report["output_validation_error"]
    assert not report["diagnostic_completed"]
    assert not (out / "scientific-quality.json").exists()


def test_mixed_replay_error_does_not_blame_radicals(tmp_path):
    binding = SimpleNamespace(
        witnesses={
            kind: SimpleNamespace(structure=SimpleNamespace(kind=kind))
            for kind in ("fraction", "radical")
        },
        source_sha256="a" * 64,
        reference_sha256="b" * 64,
    )
    quality = {
        "reference_checks": [{"id": kind} for kind in binding.witnesses],
        "source_sha256": "0" * 64,
        "reference_sha256": binding.reference_sha256,
    }
    with pytest.raises(
        ValueError, match="Scientific spatial geometry replay input identity mismatch"
    ):
        isolated_conversion._verify_fraction_geometry(quality, binding)
