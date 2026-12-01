"""Parent-supervised replay of worker fraction claims."""

import json
from types import SimpleNamespace

import fitz
import pytest

from anydoc2md import isolated_conversion
from anydoc2md.cli import main
from anydoc2md.extraction import ExtractionOptions
from anydoc2md.format_converters._pdf_scientific_geometry import file_sha256
from anydoc2md.output_qa.strict_sidecars import validate_sidecar
from .test_scientific_fraction import (
    _convert,
    _fraction,
    _glyph,
    _run,
    _simple,
    _write_reference,
)


@pytest.mark.parametrize("reconstruct", [True, False])
def test_extra_bar_forgery_fails_pdf_replay(tmp_path, monkeypatch, reconstruct):
    clean = tmp_path / "clean"
    clean.mkdir()
    source, reference = _simple(clean, "stroke")
    (genuine,) = _run(clean, source, reference, reconstruct=reconstruct)[
        "reference_checks"
    ]
    assert genuine["structural"] == "PASS"
    source, reference = _simple(tmp_path, "extra_bar")
    run = isolated_conversion.run_full_tournament

    def forge(*args, **kwargs):
        result = run(*args, **kwargs)
        (adapter,) = result.adapter_results
        path = adapter.staging_dir / "scientific-quality.json"
        receipt = json.loads(path.read_bytes())
        (honest,) = receipt["reference_checks"]
        assert honest["structural"] == "NOT VERIFIED"
        assert honest["output_ranges"] == genuine["output_ranges"]
        receipt["reference_checks"] = [genuine]
        if reconstruct:
            genuine["reconstruction"]["source_sha256"] = receipt["source_sha256"]
            receipt["receipt_math_emitted"] = True
        validate_sidecar("scientific-quality.json", receipt)
        binding = isolated_conversion._pin_fraction_binding(
            source,
            ExtractionOptions(
                "omit_strict", "scientific", reference, reconstruct=reconstruct
            ),
        )
        isolated_conversion._verify_diagnostic_binding(
            receipt, adapter.markdown_path, binding
        )
        path.write_text(json.dumps(receipt), encoding="utf-8")
        return result

    monkeypatch.setattr(isolated_conversion, "run_full_tournament", forge)
    out = _convert(tmp_path, source, reference, reconstruct)
    result = json.loads((out / "anydoc2md-result.json").read_bytes())
    assert (
        result["output_validation_error"]
        == "Scientific fraction geometry replay disagrees with the staged witness"
    )
    assert not result["diagnostic_completed"]
    assert not (out / "scientific-quality.json").exists()


def test_status_only_fraction_forgery_fails_pdf_replay(tmp_path, monkeypatch):
    # The forger never claims structural PASS; only the headline status.
    source, reference = _simple(tmp_path, "extra_bar")
    run = isolated_conversion.run_full_tournament

    def forge(*args, **kwargs):
        result = run(*args, **kwargs)
        (adapter,) = result.adapter_results
        path = adapter.staging_dir / "scientific-quality.json"
        receipt = json.loads(path.read_bytes())
        (check,) = receipt["reference_checks"]
        assert check["status"] == "NOT VERIFIED"
        assert check["literal"] == "PASS"
        assert check["structural"] == "NOT VERIFIED"
        check.update(status="PASS", reason="independent_region_text_match")
        validate_sidecar("scientific-quality.json", receipt)
        path.write_text(json.dumps(receipt), encoding="utf-8")
        return result

    monkeypatch.setattr(isolated_conversion, "run_full_tournament", forge)
    out = _convert(tmp_path, source, reference, False)
    result = json.loads((out / "anydoc2md-result.json").read_bytes())
    assert (
        result["output_validation_error"]
        == "Scientific fraction geometry replay disagrees with the staged witness"
    )
    assert not result["diagnostic_completed"]
    assert not (out / "scientific-quality.json").exists()


def _forge_receipt(monkeypatch, mutate):
    run = isolated_conversion.run_full_tournament

    def forge(*args, **kwargs):
        result = run(*args, **kwargs)
        (adapter,) = result.adapter_results
        path = adapter.staging_dir / "scientific-quality.json"
        receipt = json.loads(path.read_bytes())
        mutate(receipt)
        validate_sidecar("scientific-quality.json", receipt)
        path.write_text(json.dumps(receipt), encoding="utf-8")
        return result

    monkeypatch.setattr(isolated_conversion, "run_full_tournament", forge)


def test_literal_pass_forgery_hiding_a_fail_fails_pdf_replay(tmp_path, monkeypatch):
    source, _ = _simple(tmp_path, "stroke")
    tree = _fraction(
        [70, 67, 81, 67], _glyph("x", [68, 42, 82, 65]), _glyph("y", [68, 69, 82, 90])
    )
    # The annotation disagrees with the PDF text, so the honest row is a FAIL.
    reference = _write_reference(tmp_path, source, tree, "x\n\nz", [63, 41, 97, 93])

    def disguise_as_unresolved(receipt):
        (check,) = receipt["reference_checks"]
        assert (check["status"], check["literal"]) == ("FAIL", "FAIL")
        assert receipt["scientific_fidelity"] == "FAIL"
        check.pop("observed_sha256")
        check.update(
            status="NOT VERIFIED",
            reason="fraction_structure_unresolved",
            literal="PASS",
            structural="NOT VERIFIED",
        )
        receipt["scientific_fidelity"] = "NOT VERIFIED"

    _forge_receipt(monkeypatch, disguise_as_unresolved)
    out = _convert(tmp_path, source, reference, False)
    result = json.loads((out / "anydoc2md-result.json").read_bytes())
    assert (
        result["output_validation_error"]
        == "Scientific fraction geometry replay disagrees with the staged witness"
    )
    assert not result["diagnostic_completed"]
    assert not (out / "scientific-quality.json").exists()


def _juggle_types(receipt):
    (check,) = receipt["reference_checks"]
    check["page"] = True
    check["bbox"] = [float(n) for n in check["bbox"]]
    check["output_ranges"] = [[float(n) for n in r] for r in check["output_ranges"]]


def _rotate_page(receipt):
    receipt["pages"][0]["rotation"] = 90


def _drop_regions(receipt):
    assert receipt["regions"]
    receipt["regions"] = []
    receipt["statistics"].update(region_count=0, regions_bytes=0)


def _zero_statistics(receipt):
    receipt["statistics"]["geometry_peak_page_json_bytes"] = 0


def _flip_reconstruct_option(receipt):
    receipt["options"]["reconstruct"] = not receipt["options"]["reconstruct"]


def _forge_provenance(receipt):
    receipt["executable_provenance"]["git_revision"] = "0" * 40
    receipt["executable_provenance"]["dirty"] = False


def _forge_versions(receipt):
    receipt["adtm_version"] = "9.9.9"
    receipt["pymupdf"] = "0.0.0"


@pytest.mark.parametrize(
    "forgery",
    [
        _juggle_types,
        _rotate_page,
        _drop_regions,
        _zero_statistics,
        _flip_reconstruct_option,
        _forge_provenance,
        _forge_versions,
    ],
)
@pytest.mark.parametrize("style", ["stroke", "extra_bar"])
def test_fraction_replay_binds_types_and_page_evidence(
    tmp_path, monkeypatch, forgery, style
):
    source, reference = _simple(tmp_path, style)
    _forge_receipt(monkeypatch, forgery)
    out = _convert(tmp_path, source, reference, False)
    result = json.loads((out / "anydoc2md-result.json").read_bytes())
    assert (
        result["output_validation_error"]
        == "Scientific fraction geometry replay disagrees with the staged witness"
    )
    assert not (out / "scientific-quality.json").exists()


def test_mixed_receipt_binds_non_fraction_rows(tmp_path, monkeypatch):
    source, reference = _simple(tmp_path, "stroke")
    data = json.loads(reference.read_bytes())
    plain = dict(data["witnesses"][0], id="plain", bbox=[110, 110, 150, 140])
    plain.pop("structure")
    data["witnesses"].append(plain)
    reference.write_text(json.dumps(data), encoding="utf-8")

    def forge_plain(receipt):
        (row,) = [row for row in receipt["reference_checks"] if row["id"] == "plain"]
        assert row["status"] == "NOT VERIFIED"
        row.update(status="PASS", reason="independent_region_text_match")

    _forge_receipt(monkeypatch, forge_plain)
    out = _convert(tmp_path, source, reference, False)
    result = json.loads((out / "anydoc2md-result.json").read_bytes())
    assert (
        result["output_validation_error"]
        == "Scientific fraction geometry replay disagrees with the staged witness"
    )
    assert not (out / "scientific-quality.json").exists()


def test_honest_unresolved_fraction_is_replayed_and_published(tmp_path, monkeypatch):
    source, reference = _simple(tmp_path, "extra_bar")
    replays = []
    replay = isolated_conversion.run_scientific_worker

    def counted(*args, **kwargs):
        replays.append(args[0])
        return replay(*args, **kwargs)

    monkeypatch.setattr(isolated_conversion, "run_scientific_worker", counted)
    quality = _run(tmp_path, source, reference, reconstruct=False)
    (check,) = quality["reference_checks"]
    assert (check["status"], check["structural"]) == ("NOT VERIFIED", "NOT VERIFIED")
    assert len(replays) == 1


def test_fraction_annotation_does_not_change_page_risk_reporting(tmp_path):
    source = tmp_path / "clipped.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=160, height=145)
        page.insert_text((72, 60), "x", fontsize=12)
        page.draw_line((70, 67), (81, 67), width=0.4)
        page.insert_text((72, 85), "y", fontsize=12)
        page.insert_text((20, 110), "x + 1", fontsize=12)
        page.draw_rect(fitz.Rect(10, 10, 12, 12))
        last = page.get_contents()[-1]
        doc.update_stream(last, b"q 0 0 1 1 re W n\n" + doc.xref_stream(last) + b"\nQ")
        doc.save(source)
    tree = _fraction(
        [70, 67, 81, 67], _glyph("x", [68, 42, 82, 65]), _glyph("y", [68, 69, 82, 90])
    )
    reference = _write_reference(tmp_path, source, tree, "x\n\ny", [63, 41, 97, 93])
    quality = _run(tmp_path, source, reference, reconstruct=False)
    assert quality["reference_checks"][0]["structural"] == "PASS"
    assert any(
        "glyph_visibility_uncertain" in row["reasons"] for row in quality["regions"]
    )
    comparison = tmp_path / "without-reference"
    assert (
        main(
            [
                "convert",
                str(source),
                "--scientific",
                "--no-images",
                "--audit-mode",
                "light",
                "--output-dir",
                str(comparison),
            ]
        )
        == 1
    )
    baseline = json.loads((comparison / "scientific-quality.json").read_bytes())
    assert quality["regions"] == baseline["regions"]
    assert (
        quality["diagnostic_markdown_sha256"] == baseline["diagnostic_markdown_sha256"]
    )


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        ("large", "reference byte limit exceeded"),
        ("digest", "Scientific reference source digest mismatch"),
        ("missing", "Could not pin scientific reference"),
    ],
)
def test_fraction_pin_errors_report_the_cause_before_running_worker(
    tmp_path, monkeypatch, capsys, failure, reason
):
    source, reference = _simple(tmp_path, "stroke")
    if failure == "large":
        reference.write_bytes(reference.read_bytes() + b" " * (256 * 1024))
    elif failure == "digest":
        reference.write_text(
            reference.read_text().replace(file_sha256(source), "0" * 64),
            encoding="utf-8",
        )
    else:
        reference.unlink()
    monkeypatch.setattr(
        isolated_conversion,
        "run_full_tournament",
        lambda *_a, **_kw: pytest.fail("worker started"),
    )
    out = tmp_path / "output"
    assert (
        main(
            [
                "convert",
                str(source),
                "--scientific",
                "--no-images",
                "--scientific-reference",
                str(reference),
                "--reconstruct-math",
                "--output-dir",
                str(out),
            ]
        )
        == 2
    )
    assert reason in capsys.readouterr().err
    assert not out.exists()


def test_fraction_replay_refuses_expired_remaining_budget(tmp_path, monkeypatch):
    def no_time(*_args, **_kwargs):
        pytest.fail("replay worker started after deadline")

    source, reference = _simple(tmp_path, "stroke")
    run = isolated_conversion.run_full_tournament

    def expire(*args, **kwargs):
        result = run(*args, **kwargs)
        monkeypatch.setattr(
            isolated_conversion, "time", SimpleNamespace(monotonic=lambda: float("inf"))
        )
        return result

    monkeypatch.setattr(isolated_conversion, "run_full_tournament", expire)
    monkeypatch.setattr(isolated_conversion, "run_scientific_worker", no_time)
    out = _convert(tmp_path, source, reference, True)
    result = json.loads((out / "anydoc2md-result.json").read_bytes())
    assert (
        "geometry replay exceeded the job deadline" in result["output_validation_error"]
    )
    assert not (out / "scientific-quality.json").exists()
