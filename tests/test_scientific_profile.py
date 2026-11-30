import json

import fitz
import pytest

from anydoc2md import ExtractionOptions
from anydoc2md.cli import main
from anydoc2md.format_converters import _pdf_scientific, pdf_converter
from anydoc2md.format_converters._pdf_scientific_geometry import (
    file_sha256,
    iter_geometry,
)
from anydoc2md.output_qa.scientific_reference import (
    MATH_CONTRACT,
    load_references,
)

SCIENTIFIC = ExtractionOptions("omit_strict", "scientific")


@pytest.fixture
def scientific_pdf(tmp_path):
    path = tmp_path / "science.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 105), "a/b = -3 mA")
        page.draw_line((80, 135), (135, 135))
        doc.save(path)
    return path


def _reference(source, target, expected, **row):
    target.write_text(
        json.dumps(
            {
                "source_sha256": file_sha256(source),
                "annotation_version": 1,
                "contract": "scientific-source-reference-1",
                "witnesses": [
                    {
                        "id": "authored-equation",
                        "page": 1,
                        "bbox": [65, 90, 160, 112],
                        "evidence_type": "authored_structure",
                        "expected": expected,
                        "annotation": "Source generating commands in this test",
                        "interpretation": "A quotient with a signed numerical value and unit.",
                        "qualifiers": ["mA"],
                        "relationships": ["a divided by b"],
                    }
                    | row
                ],
            }
        )
    )


@pytest.mark.parametrize(
    "expected,status", [("a/b = -3 mA", "PASS"), ("a b = 3 mA", "FAIL")]
)
def test_source_to_geometry_protected_output_and_hard_gate(
    scientific_pdf, tmp_path, expected, status, monkeypatch
):
    def forbidden(*args, **kwargs):
        pytest.fail("scientific run called an audit, project extension or repair")

    monkeypatch.setattr("requests.sessions.Session.request", forbidden)
    monkeypatch.setattr(
        "anydoc2md.format_converters.tournament.orchestrator.load_judge_settings_from_env",
        forbidden,
    )
    monkeypatch.setattr(
        "anydoc2md.format_converters.tournament.orchestrator.apply_fix_extensions",
        forbidden,
    )
    monkeypatch.setattr(
        "anydoc2md.format_converters.tournament.orchestrator.apply_paragraph_continuity_repair",
        forbidden,
    )
    monkeypatch.setattr("anydoc2md.output_qa.runner.load_qa_extension", forbidden)
    monkeypatch.setattr("anydoc2md.cli.stage_project_scaffolds", forbidden)
    references = tmp_path / "annotation.json"
    _reference(scientific_pdf, references, expected)
    out, stage = tmp_path / "result", tmp_path / "stage"
    assert (
        main(
            [
                "convert",
                str(scientific_pdf),
                "-o",
                str(out),
                "--no-images",
                "--audit-mode",
                "light",
                "--scientific",
                "--scientific-reference",
                str(references),
                "--staging-dir",
                str(stage),
            ]
        )
        == 1
    )
    result = json.loads((out / "anydoc2md-result.json").read_text())
    assert result["winner"] is None and result["adapter_results"][0]["status"] == "ok"
    assert result["diagnostic_completed"] is True
    assert not (out / "index.md").exists() and result["audit_history"] == []
    quality = json.loads((out / "scientific-quality.json").read_text())
    raw = next(stage.glob("job-*/inhouse/index.md"))
    assert file_sha256(raw) == quality["diagnostic_markdown_sha256"]
    assert not quality["receipt_math_emitted"]
    assert file_sha256(references) == quality["reference_sha256"]
    assert quality["reference_checks"][0]["status"] == status
    assert quality["consumer_eligible"] is False
    assert quality["scientific_fidelity"] == (
        "FAIL" if status == "FAIL" else "NOT VERIFIED"
    )
    first, last = quality["reference_checks"][0]["output_ranges"][0]
    assert raw.read_bytes()[first:last] == b"a/b = -3 mA"
    assert "horizontal_stroke_candidate" in {
        r for row in quality["regions"] for r in row["reasons"]
    }
    (page,) = iter_geometry(scientific_pdf)
    span = page["blocks"][0]["lines"][0]["spans"][0]
    assert span["chars"][0]["c"] == "a" and span["chars"][0]["origin"] == (72.0, 105.0)
    assert page["drawings"][0]["items"] == [["l", (80.0, 135.0), (135.0, 135.0)]]


@pytest.mark.parametrize(
    ("authored", "mutation"),
    [
        ("a/b", "a b"),
        ("x\u00b2", "x2"),
        ("10^-6", "10^6"),
        ("a \u2264 b", "a \u2265 b"),
        ("-6.0", "6.0"),
        ("2 \u00d7 8", "2  8"),
        (r"\frac{a}{b}+\frac{c}{d}", r"\frac{a}{d}+\frac{c}{b}"),
        (r"\sqrt[3]{x}", r"\sqrt{x}"),
        (r"\sqrt{x+1}", r"\sqrt{x}+1"),
        ("3 mA", "3 A"),
        ("4 | -8", "-8 | 4"),
        ("4 || 9", "4 | 0 | 9"),
        ("4 | -8\n1 | 2", "A | B\n4 | -8\n1 | 2"),
    ],
)
def test_pdf_witness_detects_individual_output_corruption(
    tmp_path, monkeypatch, authored, mutation
):
    source = tmp_path / "from-authored-reference.pdf"
    with fitz.open() as doc:
        doc.new_page().insert_text(
            (72, 80), "Prior page ensures a nonzero mapped offset."
        )
        page = doc.new_page()
        writer = fitz.TextWriter(page.rect)
        font = fitz.Font("cjk" if any(ord(ch) > 255 for ch in authored) else "helv")
        for index, row in enumerate(authored.splitlines()):
            writer.append((72, 105 + index * 14), row, font=font, fontsize=11)
        writer.write_text(page)
        doc.save(source)
    reference = tmp_path / "region.json"
    _reference(source, reference, authored, page=2, bbox=[65, 90, 400, 132])
    options = ExtractionOptions("omit_strict", "scientific", reference)

    def run(name, expected, status):
        result = pdf_converter.convert(source, tmp_path / name, options=options)
        quality = json.loads(
            (result.staging_dir / "scientific-quality.json").read_bytes()
        )
        (check,) = quality["reference_checks"]
        ((start, end),) = check["output_ranges"]
        assert start > len(b"Prior page ensures a nonzero mapped offset.")
        assert result.index_md.read_bytes()[start:end].decode() == expected
        assert check["status"] == status
        assert not quality["consumer_eligible"]

    run("unaltered", authored, "PASS")
    original = _pdf_scientific.block_text

    def corrupt(block):
        text = original(block)
        return mutation if text == authored else text

    monkeypatch.setattr(_pdf_scientific, "block_text", corrupt)
    run("corrupted", mutation, "FAIL")


@pytest.mark.parametrize("expected", ["$x$$", "$$$x$$$", "$  $"])
def test_math_reference_rejects_bad_delimiters(scientific_pdf, tmp_path, expected):
    reference = tmp_path / "reference.json"
    _reference(scientific_pdf, reference, expected, representation=MATH_CONTRACT)
    with pytest.raises(ValueError, match="Invalid mathematical delimiters"):
        load_references(reference, file_sha256(scientific_pdf))


def test_literal_dollars_and_clipped_mapping(scientific_pdf, tmp_path):
    reference = tmp_path / "reference.json"
    _reference(
        scientific_pdf,
        reference,
        r"Price \$5. Then $x$ and $$x+1$$.",
        representation=MATH_CONTRACT,
        bbox=[73, 90, 160, 112],
    )
    options = ExtractionOptions("omit_strict", "scientific", reference)
    result = pdf_converter.convert(scientific_pdf, tmp_path / "out", options=options)
    quality = json.loads((result.staging_dir / "scientific-quality.json").read_bytes())
    assert quality["reference_checks"][0]["status"] == "NOT VERIFIED"
    with pytest.raises(ValueError, match="require the scientific profile"):
        ExtractionOptions(reference=__file__)


@pytest.mark.parametrize("installed", ["9.8.7", None])
def test_receipt_uses_only_distribution_metadata(
    scientific_pdf, tmp_path, monkeypatch, installed
):
    original = _pdf_scientific.metadata.version

    def package_version(name):
        if name != "any-doc-to-md":
            return original(name)
        if installed is None:
            raise _pdf_scientific.metadata.PackageNotFoundError(name)
        return installed

    monkeypatch.setattr(_pdf_scientific.metadata, "version", package_version)
    result = pdf_converter.convert(
        scientific_pdf, tmp_path / "diagnostic", options=SCIENTIFIC
    )
    quality = json.loads((result.staging_dir / "scientific-quality.json").read_bytes())
    assert quality["adtm_version"] == installed
