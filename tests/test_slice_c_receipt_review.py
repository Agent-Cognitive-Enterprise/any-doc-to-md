"""Regression coverage for the Slice C producing-path review findings."""

import json
import os

import fitz
import pytest

from anydoc2md import ExtractionOptions, isolated_conversion
from anydoc2md.cli import main
from anydoc2md.format_converters._pdf_scientific_geometry import (
    file_sha256,
    iter_geometry,
)
from anydoc2md.format_converters.tournament.orchestrator import run_full_tournament


_STRICT = ExtractionOptions("omit_strict")
_SCIENCE = ExtractionOptions("omit_strict", "scientific")
_URL = (
    "https://www.who.int/publications/guidelines-for-drinking-water-quality-"
    "fourth-edition-incorporating-the-first-addendum"
)


def _text_pdf(path, *, pages=1, footer=None):
    with fitz.open() as doc:
        for _ in range(pages):
            page = doc.new_page()
            page.insert_text(
                (50, 200),
                "The document contains an ordinary source paragraph for native conversion.\n"
                "Consistent sampling should retain complete body text during strict extraction.\n"
                "Measurements and observations are preserved in the output without illustration assets.\n"
                "This longer passage also separates ordinary content from repeated footer furniture.",
                fontsize=9,
            )
            if footer:
                page.insert_text((40, 810), footer, fontsize=7)
        doc.save(path)


def _data(root, name):
    return json.loads((root / name).read_bytes())


def test_strict_cli_preserves_long_source_url_in_furniture_receipt(tmp_path):
    source = tmp_path / "url.pdf"
    _text_pdf(source, pages=8, footer=_URL + " QKsomethinglongword1")
    api = run_full_tournament(
        source, tmp_path / "api", options=_STRICT, audit_mode="light"
    )
    assert api.winner == "inhouse"
    drops = _data(api.winner_staging_dir, "removed-blocks.json")
    assert any(
        _URL in row["text"] and "QKsomethinglongword1" in row["text"] for row in drops
    )
    out = tmp_path / "out"
    assert main(["convert", str(source), "-o", str(out), "--no-images"]) == 0
    assert (out / "index.md").is_file()


def test_long_paths_are_not_rejected_in_error_receipts(tmp_path, monkeypatch):
    from anydoc2md.format_converters import pdf_converter

    source = tmp_path / "source.pdf"
    _text_pdf(source)
    long_path = "assets/" + "technical-notes_" * 10

    def fail(*args, **kwargs):
        raise ValueError("Could not process " + long_path)

    monkeypatch.setattr(pdf_converter, "convert", fail)
    out = tmp_path / "out"
    assert main(["convert", str(source), "-o", str(out), "--no-images"]) == 1
    payload = _data(out, "anydoc2md-result.json")
    assert long_path in payload["adapter_results"][0]["error_message"]


def test_child_does_not_import_modules_from_caller_directory(tmp_path, monkeypatch):
    cwd = tmp_path / "documents"
    cwd.mkdir()
    for module in ("fitz", "json", "resource"):
        (cwd / f"{module}.py").write_text(
            f"raise RuntimeError('unexpected {module} from document directory')\n",
            encoding="utf-8",
        )
    source, target = tmp_path / "source.pdf", tmp_path / "jobs"
    _text_pdf(source)
    monkeypatch.chdir(cwd)
    old = os.environ.get("PYTHONPATH", "")
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(("", ".", str(cwd), old)))
    result = run_full_tournament(source, target, options=_SCIENCE)
    (adapter,) = result.adapter_results
    assert adapter.status == "ok", adapter.error_message
    assert _data(adapter.staging_dir, "scientific-quality.json")["execution"] == "PASS"


def _annotated_power(source, reference):
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 75), "x", fontsize=12)
        page.insert_text((78, 71), "2", fontsize=8)
        doc.save(source)
    reference.write_text(
        json.dumps(
            {
                "contract": "scientific-source-reference-1",
                "source_sha256": file_sha256(source),
                "annotation_version": 1,
                "witnesses": [
                    {
                        "id": "power",
                        "page": 1,
                        "bbox": [70, 50, 100, 90],
                        "expected": "x2",
                        "evidence_type": "authored_structure",
                        "annotation": "Authored fixture",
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
    "change",
    [
        None,
        "markdown",
        "missing_markdown",
        "expression",
        "operands",
        "source_sha256",
        "page",
        "glyph_ids",
    ],
)
def test_cli_only_delivers_valid_diagnostic_receipts(tmp_path, monkeypatch, change):
    source, reference, output = (
        tmp_path / name for name in ("source.pdf", "witness.json", "result")
    )
    _annotated_power(source, reference)
    original = isolated_conversion.run_full_tournament

    def after_conversion(*args, **kwargs):
        result = original(*args, **kwargs)
        (item,) = result.adapter_results
        assert item.succeeded
        quality = _data(item.staging_dir, "scientific-quality.json")
        assert quality["receipt_math_emitted"]
        if change == "markdown":
            item.markdown_path.write_text("Different staged bytes", encoding="utf-8")
        elif change == "missing_markdown":
            item.markdown_path.unlink()
        elif change:
            record = quality["reference_checks"][0]["reconstruction"]
            record["expression" if change == "operands" else change] = {
                "expression": "$x^{}$",
                "source_sha256": "not-a-digest",
                "operands": "$z^{9}$",
                "page": True,
                "glyph_ids": [[0, 0, 0, "0"], [0, 0, 1, 0]],
            }[change]
            (item.staging_dir / "scientific-quality.json").write_text(
                json.dumps(quality), encoding="utf-8"
            )
        return result

    monkeypatch.setattr(isolated_conversion, "run_full_tournament", after_conversion)
    assert (
        main(
            [
                "convert",
                str(source),
                "-o",
                str(output),
                "--no-images",
                "--scientific",
                "--scientific-reference",
                str(reference),
                "--reconstruct-math",
            ]
        )
        == 1
    )
    result = _data(output, "anydoc2md-result.json")
    assert result["diagnostic_completed"] == (change is None)
    assert not (output / "index.md").exists()
    assert (output / "scientific-quality.json").is_file() == (change is None)
    if change:
        assert result["output_validation_error"]
        assert result["adapter_results"][0]["status"] == "output_rejected"


def test_disjoint_raster_does_not_withhold_visible_text(tmp_path):
    source = tmp_path / "image.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 75), "x", fontsize=12)
        pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 8, 8), 0)
        pixmap.clear_with(0)
        page.insert_image(fitz.Rect(200, 200, 248, 248), pixmap=pixmap)
        page.insert_text((205, 225), "y", fontsize=12)
        page.insert_image(fitz.Rect(200, 200, 248, 248), pixmap=pixmap)
        doc.save(source)
    (page,) = iter_geometry(source)
    glyphs = {
        char["c"]: char["visibility"]
        for block in page["blocks"]
        for line in block["lines"]
        for span in line["spans"]
        for char in span["chars"]
    }
    assert glyphs == {"x": "visible", "y": "uncertain"}
