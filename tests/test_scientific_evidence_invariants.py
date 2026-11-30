import json

import fitz
import pytest

from anydoc2md import ExtractionOptions
from anydoc2md.scientific_budget import ScientificBudget
from anydoc2md.cli import main
from anydoc2md.format_converters import pdf_converter
from anydoc2md.format_converters._pdf_scientific_geometry import (
    file_sha256,
    iter_geometry,
)
from anydoc2md.output_qa.scientific_reference import compare_ranges


@pytest.mark.parametrize(
    ("kind", "disposition"),
    [
        ("visible", "visible"),
        ("hidden", "invisible"),
        ("transparent", "invisible"),
        ("faint", "uncertain"),
        ("duplicate", "conflicting"),
        ("contradictory", "conflicting"),
        ("covered", "uncertain"),
        ("clipped", "uncertain"),
        ("rotated", "uncertain"),
    ],
)
def test_pdf_paint_disposition(tmp_path, kind, disposition):
    path = tmp_path / "paint.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text(
            (72, 80),
            "X",
            render_mode=3 if kind == "hidden" else 0,
            fill_opacity={"transparent": 0, "faint": 0.4}.get(kind, 1),
        )
        if kind in {"duplicate", "contradictory"}:
            page.insert_text((72, 80), "X" if kind == "duplicate" else "Y")
        if kind == "covered":
            page.draw_rect(fitz.Rect(68, 63, 95, 89), color=None, fill=(1, 1, 1))
        if kind == "clipped":
            stream = page.get_contents()[0]
            doc.update_stream(
                stream, b"q 72 760 5 30 re W n\n" + doc.xref_stream(stream) + b"Q\n"
            )
        if kind == "rotated":
            page.set_rotation(90)
        doc.save(path)
    (data,) = iter_geometry(path, budget=ScientificBudget())
    glyphs = [
        ch
        for b in data["blocks"]
        for line in b["lines"]
        for s in line["spans"]
        for ch in s["chars"]
    ]
    assert data["text_paint"]
    assert any(ch["c"] == "X" and ch["visibility"] == disposition for ch in glyphs)


@pytest.mark.parametrize(
    "ranges",
    [
        [(0, 3), (2, 4)],
        [(0, 3), (0, 3)],
        [(3, 4), (0, 3)],
        [(1, 3)],
        [(0, 5)],
        [(0, 0)],
        [(-1, 3)],
        [(False, 3)],
    ],
)
def test_invalid_ranges_do_not_pass(ranges):
    assert (
        compare_ranges("\u2260x", ranges, "\u2260x".encode())["status"]
        == "NOT VERIFIED"
    )


def test_utf8_range_uses_byte_boundaries():
    assert (
        compare_ranges("\u2260", [(15, 18)], "\u2260x".encode(), offset=15)["status"]
        == "PASS"
    )


def write_power_reference(path, source, expected="x2"):
    path.write_text(
        json.dumps(
            {
                "contract": "scientific-source-reference-1",
                "source_sha256": file_sha256(source),
                "annotation_version": 1,
                "witnesses": [
                    {
                        "id": "independent-power",
                        "page": 1,
                        "bbox": [70, 50, 100, 90],
                        "expected": expected,
                        "evidence_type": "authored_structure",
                        "annotation": "Authored power witness",
                        "interpretation": "x squared",
                        "qualifiers": [],
                        "relationships": [],
                        "structure": {
                            "contract": "scientific-structure-reference-1",
                            "kind": "raised_power",
                            "glyphs": ["x", "2"],
                            "operands": ["x", "2"],
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


@pytest.mark.parametrize(
    ("variant", "structure"),
    [
        ("raised", "PASS"),
        ("baseline", "FAIL"),
        ("hidden", "NOT VERIFIED"),
        ("wide", "NOT VERIFIED"),
        ("ambiguous", "FAIL"),
    ],
)
def test_structural_power_differs_from_flattened_text(tmp_path, variant, structure):
    source = tmp_path / "expression.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 75), "yx" if variant == "ambiguous" else "x", fontsize=12)
        page.insert_text(
            (
                95 if variant == "wide" else 84 if variant == "ambiguous" else 78,
                75 if variant == "baseline" else 71,
            ),
            "2",
            fontsize=12 if variant == "baseline" else 8,
            render_mode=3 if variant == "hidden" else 0,
        )
        doc.save(source)
    reference = tmp_path / "reference.json"
    write_power_reference(
        reference, source, expected="yx2" if variant == "ambiguous" else "x2"
    )
    directory = tmp_path / "out"
    pdf_converter.convert(
        source,
        directory,
        options=ExtractionOptions(
            "omit_strict", "scientific", reference, reconstruct=True
        ),
    )
    receipt = json.loads((directory / "scientific-quality.json").read_bytes())
    (check,) = receipt["reference_checks"]
    assert check["structural"] == structure
    if variant in {"raised", "baseline"}:
        assert check["mapping"] == check["literal"] == "PASS"
    if variant == "raised":
        assert check["reconstruction"]["expression"] == "$x^{2}$"
        assert check["reconstruction"]["source_sha256"] == file_sha256(source)
        assert len(check["reconstruction"]["glyph_ids"]) == 2
    else:
        assert check["reconstruction"] is None
    assert not receipt["consumer_eligible"]


@pytest.mark.parametrize("overlay_x", [84, 98])
def test_composite_requires_painted_overlay_and_operand_ownership(tmp_path, overlay_x):
    source = tmp_path / "operator.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        font = fitz.Font("cjk")
        writer = fitz.TextWriter(page.rect)
        for x, char in [(72, "a"), (79, "="), (overlay_x, "\u0338"), (87, "b")]:
            writer.append((x, 75), char, font=font, fontsize=12)
        writer.write_text(page)
        doc.save(source)
    reference = tmp_path / "reference.json"
    write_power_reference(reference, source)
    spec = json.loads(reference.read_bytes())
    spec["witnesses"][0].update(
        expected="a=\u0338 b",
        bbox=[68, 50, 115, 90],
        structure={
            "contract": "scientific-structure-reference-1",
            "kind": "overlaid_inequality",
            "glyphs": ["=", "\u0338"],
            "operands": ["a", "b"],
        },
    )
    reference.write_text(json.dumps(spec), encoding="utf-8")
    directory = tmp_path / "out"
    pdf_converter.convert(
        source,
        directory,
        options=ExtractionOptions(
            "omit_strict", "scientific", reference, reconstruct=True
        ),
    )
    receipt = json.loads((directory / "scientific-quality.json").read_bytes())
    (check,) = receipt["reference_checks"]
    if overlay_x == 84:
        assert check["mapping"] == check["literal"] == check["structural"] == "PASS"
        assert check["reconstruction"]["expression"] == r"$a \ne b$"
    else:
        assert check["structural"] != "PASS"
        assert check["reconstruction"] is None


def test_cli_reconstruction_is_receipt_only(tmp_path):
    source = tmp_path / "source.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 75), "x", fontsize=12)
        page.insert_text((78, 71), "2", fontsize=8)
        doc.save(source)
    reference, out = tmp_path / "reference.json", tmp_path / "result"
    write_power_reference(reference, source)
    assert (
        main(
            [
                "convert",
                str(source),
                "-o",
                str(out),
                "--no-images",
                "--scientific",
                "--scientific-reference",
                str(reference),
                "--reconstruct-math",
            ]
        )
        == 1
    )
    receipt = json.loads((out / "scientific-quality.json").read_bytes())
    assert receipt["reference_checks"][0]["reconstruction"]["expression"] == "$x^{2}$"
    assert not receipt["consumer_eligible"] and not (out / "index.md").exists()
