"""Exercise paint and scientific rule receipts using actual PDF drawing commands."""

import json

import fitz
import pytest

from anydoc2md import ExtractionOptions
from anydoc2md._llm_judge_prompting import _traits_summary
from anydoc2md.cli import main
from anydoc2md.format_converters import pdf_converter
from anydoc2md.format_converters._pdf_scientific_geometry import block_risks
from anydoc2md.format_converters.classification.classify_document import classify

SCIENTIFIC = ExtractionOptions("omit_strict", "scientific")


def _add_mask_and_shading(document, page):
    mask = document.get_new_xref()
    document.update_object(
        mask,
        "<< /Type /XObject /Subtype /Image /Width 8 /Height 8 /ImageMask true /BitsPerComponent 1 >>",
    )
    document.update_stream(mask, b"\xaa" * 8)
    _, resources = document.xref_get_key(page.xref, "Resources")
    xref = int(resources.split()[0])
    document.xref_set_key(xref, "XObject", f"<< /Im1 {mask} 0 R >>")
    document.xref_set_key(
        xref,
        "Shading",
        "<< /Sh1 << /ShadingType 2 /ColorSpace /DeviceRGB /Coords [100 400 160 400] "
        "/Function << /FunctionType 2 /Domain [0 1] /C0 [0 0 0] /C1 [1 1 1] /N 1 >> "
        "/Extend [true true] >> >>",
    )
    stream = page.get_contents()[0]
    document.update_stream(
        stream,
        document.xref_stream(stream)
        + b"\nq 50 0 0 50 200 400 cm /Im1 Do Q\nq 100 400 60 60 re W n /Sh1 sh Q\n",
    )


def test_mask_and_shading_are_reported_without_extracting_images(tmp_path, monkeypatch):
    source = tmp_path / "paint.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text(
            (72, 70),
            "Source labels and body text remain available beside the mask and shading.",
        )
        _add_mask_and_shading(doc, page)
        doc.save(source)

    def forbidden(*args, **kwargs):
        raise AssertionError("Strict paint inspection requested image bytes")

    monkeypatch.setattr(fitz.Document, "extract_image", forbidden)
    monkeypatch.setattr(fitz.Page, "get_image_info", forbidden)
    monkeypatch.setattr(fitz.Page, "get_pixmap", forbidden)
    strict = tmp_path / "strict"
    assert main(["convert", str(source), "-o", str(strict), "--no-images"]) == 0
    receipt = json.loads((strict / "omitted-visuals.json").read_bytes())
    assert [row["kind"] for row in receipt["omitted_raster_placements"]] == [
        "fill-imgmask"
    ]
    assert [row["kind"] for row in receipt["unresolved_shadings"]] == ["fill-shade"]
    assert not (strict / "images").exists()
    result = json.loads((strict / "anydoc2md-result.json").read_bytes())
    assert result["traits"]["image_count"] == 1
    assert (
        result["traits"]["table_count"] is None
        and result["traits"]["is_table_heavy"] is None
    )
    assert "Source tables: not assessed" in _traits_summary(
        classify(source, omit_images=True)
    )
    scientific = tmp_path / "scientific"
    assert (
        main(
            [
                "convert",
                str(source),
                "-o",
                str(scientific),
                "--no-images",
                "--scientific",
            ]
        )
        == 1
    )
    quality = json.loads((scientific / "scientific-quality.json").read_bytes())
    omissions = [
        row
        for row in quality["regions"]
        if "visual_dependency_unresolved" in row["reasons"]
    ]
    assert {row["reasons"][1] for row in omissions} == {"fill-imgmask", "fill-shade"}
    assert not (scientific / "index.md").exists()


def test_tex_style_filled_fraction_bar_and_table_rules(tmp_path):
    source = tmp_path / "rules.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 72), "a")
        page.insert_text((72, 100), "b")
        page.draw_rect(fitz.Rect(70, 80, 90, 80.4), color=None, fill=(0, 0, 0))
        for y in (200, 219, 238):
            page.draw_rect(fitz.Rect(80, y, 220, y + 0.4), color=None, fill=(0, 0, 0))
        for x in (80, 150, 220):
            page.draw_rect(
                fitz.Rect(x, 200, x + 0.4, 238.4), color=None, fill=(0, 0, 0)
            )
        page.draw_rect(fitz.Rect(70, 300, 130, 309), color=None, fill=(0, 0, 0))
        doc.save(source)
    directory = tmp_path / "diagnostics"
    pdf_converter.convert(source, directory, options=SCIENTIFIC)
    quality = json.loads((directory / "scientific-quality.json").read_bytes())
    fractions = [
        r for r in quality["regions"] if "stacked_fraction_candidate" in r["reasons"]
    ]
    grids = [r for r in quality["regions"] if "table_grid_candidate" in r["reasons"]]
    assert len(fractions) == len(grids) == 1
    assert fractions[0]["bbox"][:3] == [70.0, 80.0, 90.0]
    assert all(r["status"] == "NOT VERIFIED" for r in fractions + grids)
    assert not quality["consumer_eligible"]
    (thick,) = [r for r in quality["regions"] if r["bbox"][1] == 300.0]
    assert thick["reasons"] == ["grid_or_diagram_candidate"]


def test_filled_vector_figures_are_reported_like_stroked_ones(tmp_path):
    source = tmp_path / "figures.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 60), "Figure 2 compares three filled bars and an arrow.")
        for index, height in enumerate((40, 80, 60)):
            left = 300 + index * 30
            page.draw_rect(
                fitz.Rect(left, 400 - height, left + 20, 400),
                color=None,
                fill=(0, 0, 1),
            )
        arrow = [(100, 500), (140, 510), (100, 520), (100, 500)]
        page.draw_polyline(arrow, color=None, fill=(0, 0, 0))
        page.draw_polyline(
            [(point[0] + 100, point[1]) for point in arrow], color=(0, 0, 0)
        )
        doc.save(source)
    directory = tmp_path / "diagnostics"
    pdf_converter.convert(source, directory, options=SCIENTIFIC)
    quality = json.loads((directory / "scientific-quality.json").read_bytes())
    drawn = [r for r in quality["regions"] if "/draw" in r["id"]]
    bars = [r for r in drawn if 300 <= r["bbox"][0] < 400]
    filled_arrow = [r for r in drawn if r["bbox"][0] == 100.0]
    stroked_arrow = [r for r in drawn if r["bbox"][0] == 200.0]
    assert len(bars) == 3 and len(filled_arrow) == len(stroked_arrow) == 1
    assert {reason for row in bars for reason in row["reasons"]} == {
        "grid_or_diagram_candidate"
    }
    assert filled_arrow[0]["reasons"] == stroked_arrow[0]["reasons"]
    assert all(row["status"] == "NOT VERIFIED" for row in drawn)
    assert not quality["consumer_eligible"]


@pytest.mark.parametrize(
    ("text", "flagged"),
    [
        ("x + 1", True),
        ("x - 1", True),
        ("a value of -6.0 mA", True),
        ("10^-6", True),
        ("a+b", True),
        ("-.5 V", True),
        ("a well-known result", False),
        ("measured on 2026-11-30", False),
        ("COVID-19 cases", False),
        ("version 1.2-3", False),
        ("2x-3y", True),
        ("x^2", True),
        ("a*b", True),
        ("box BX-47 and positions 2-5", False),
    ],
)
def test_ascii_operator_equation_candidates(tmp_path, text, flagged):
    from anydoc2md.format_converters._pdf_scientific_geometry import block_text, iter_geometry

    source = tmp_path / "operators.pdf"
    with fitz.open() as doc:
        doc.new_page().insert_text((50, 70), text)
        doc.save(source)
    (page,) = iter_geometry(source)
    (block,) = page["blocks"]
    assert ("equation_candidate" in block_risks(block, block_text(block))) is flagged
