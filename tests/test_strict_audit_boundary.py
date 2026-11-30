import base64
import json

import fitz
import pytest

from anydoc2md import ExtractionOptions
from anydoc2md.cli import main
from anydoc2md.format_converters.tournament import audit
from anydoc2md.format_converters.tournament.orchestrator import run_full_tournament
from anydoc2md.llm_judge import JudgeVerdict
from anydoc2md.output_qa.strict_images import validate_image_free
from anydoc2md.settings import JudgeSettings


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "plain.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text(
            (50, 50),
            "The source text remains visible and provides an ordinary test document.",
        )
        doc.save(path)
    return path


def _white_png() -> bytes:
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 1, 1), 0)
    pixmap.clear_with(255)  # deterministic bytes
    return pixmap.tobytes("png")


_PNG = _white_png()


def _verdict(confidence="high"):
    return JudgeVerdict("inhouse", confidence, "", {}, "dummy", 0)


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("mode", ["light", "auto"])
@pytest.mark.parametrize("promote", [False, True])
def test_audit_matrix(source, tmp_path, monkeypatch, strict, mode, promote):
    paths = []

    def judge(candidate, source, traits, *, audit_pdf_path, settings):
        assert audit_pdf_path.is_file()
        paths.append(audit_pdf_path)
        assert (audit_pdf_path.parent != candidate.staging_dir) == strict
        return _verdict()

    monkeypatch.setattr(audit, "judge_candidate_against_source", judge)
    options = ExtractionOptions("omit_strict" if strict else "full_fidelity")
    result = run_full_tournament(
        source,
        tmp_path / "stage",
        audit_mode=mode,
        promote=promote,
        options=options,
        judge_settings=JudgeSettings(url="http://unused.invalid", model="dummy"),
    )
    assert result.winner == "inhouse"
    assert result.promoted == promote
    assert len(paths) == (mode == "auto")
    if strict:
        assert not (result.winner_staging_dir / "audit_candidate.pdf").exists()


@pytest.mark.parametrize("promote", [False, True])
@pytest.mark.parametrize(
    "failure",
    [
        "timeout",
        "fallback",
        "late_file",
        "late_unknown_field",
        "late_payload",
        "encoded_text",
    ],
)
def test_strict_audit_outcomes(source, tmp_path, monkeypatch, promote, failure):
    def judge(candidate, source, traits, *, audit_pdf_path, settings):
        if failure == "timeout":
            raise TimeoutError("simulated interruption")
        if failure == "fallback":
            return _verdict("error")
        if failure == "late_file":
            (candidate.staging_dir / "unexpected.bin").write_bytes(b"unexpected")
        elif failure == "late_unknown_field":
            # Closed schema: an undeclared field is refused before value checks.
            path = candidate.staging_dir / "omitted-visuals.json"
            receipt = json.loads(path.read_bytes())
            receipt["payload"] = "iVBORw0KGgo"
            path.write_text(json.dumps(receipt), encoding="utf-8")
            with pytest.raises(ValueError, match="omitted-visuals.json: schema mismatch"):
                validate_image_free(candidate.staging_dir)
        elif failure == "late_payload":
            # A schema-valid free-text field still cannot carry encoded media,
            # including base64 shifted off alignment by a one-character prefix.
            path = candidate.staging_dir / "adapter_result.json"
            receipt = json.loads(path.read_bytes())
            receipt["stderr"] = "x" + base64.b64encode(_PNG).decode()
            path.write_text(json.dumps(receipt), encoding="utf-8")
            # The inventory pin also refuses this tree; prove the guard does too.
            with pytest.raises(ValueError, match=r"adapter_result.json at \$\.stderr"):
                validate_image_free(candidate.staging_dir)
        else:
            path = candidate.staging_dir / "removed-blocks.json"
            path.write_text(
                json.dumps(
                    [
                        {
                            "page": 1,
                            "bbox": [0, 0, 1, 1],
                            "reason": "below min_text_len",
                            "text": base64.b64encode(
                                b'<svg xmlns="http://www.w3.org/2000/svg"/>'
                            ).decode(),
                            "threshold": 10,
                        }
                    ]
                ),
                encoding="utf-8",
            )
        return _verdict()

    monkeypatch.setattr(audit, "judge_candidate_against_source", judge)
    result = run_full_tournament(
        source,
        tmp_path / "stage",
        promote=promote,
        options=ExtractionOptions("omit_strict"),
        judge_settings=JudgeSettings(url="http://unused.invalid", model="dummy"),
    )
    if failure == "fallback":
        assert result.winner == "inhouse"
    else:
        assert (
            result.winner is None
            and result.winner_staging_dir is None
            and not result.promoted
        )


def test_cli_rejects_active_media_but_not_literal_examples(
    source, tmp_path, monkeypatch
):
    from anydoc2md.format_converters import pdf_converter

    original = pdf_converter._assemble
    for index, markup in enumerate(
        [
            '<div background="https://unused.invalid/render"></div>',
            "[asset](diagram.heic)",
            "`<img src=a>`",
        ]
    ):
        monkeypatch.setattr(
            pdf_converter, "_assemble", lambda *args: original(*args) + "\n" + markup
        )
        destination = tmp_path / str(index)
        rc = main(["convert", str(source), "-o", str(destination), "--no-images"])
        assert (rc, (destination / "index.md").exists()) == (
            (0, True) if index == 2 else (1, False)
        )
