from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import fitz
import pytest

from anydoc2md import ExtractionOptions
from anydoc2md.cli import main
from anydoc2md.format_converters import pdf_converter
from anydoc2md.format_converters.tournament.orchestrator import run_full_tournament
from anydoc2md.format_converters.tournament import runner
from anydoc2md.output_qa.runner import run_all
from anydoc2md.output_qa.strict_images import image_markup, validate_image_free

STRICT = ExtractionOptions("omit_strict")


@pytest.fixture
def illustrated_pdf(tmp_path: Path) -> Path:
    pdf = tmp_path / "illustrated.pdf"
    with fitz.open() as document:
        page = document.new_page()
        image = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 10, 10), False)
        image.clear_with(128)
        page.insert_image(fitz.Rect(64, 100, 164, 200), pixmap=image)
        page.insert_text(
            (64, 70), "This diagram shows a reference scale used in a measurement."
        )
        page.insert_text(
            (64, 220),
            "Figure 1: A meaningful caption that is retained without the illustration.",
        )
        page.draw_line((70, 280), (200, 280))
        document.save(pdf)
    return pdf


def _forbidden(*args, **kwargs):
    pytest.fail("image extraction, rendering, annotation or download was attempted")


def test_pdf_cli_and_api_skip_image_bytes(illustrated_pdf, tmp_path, monkeypatch):
    full = pdf_converter.convert(illustrated_pdf, tmp_path / "full")
    assert (
        full.image_count == 1
        and sum(p.stat().st_size for p in full.images_dir.iterdir()) > 0
    )
    real_textpage = fitz.Page.get_textpage
    real_get_text = fitz.Page.get_text

    def textpage(self, *args, **kwargs):
        flags = kwargs.get("flags", args[1] if len(args) > 1 else 0)
        assert not (flags & fitz.TEXT_PRESERVE_IMAGES)
        return real_textpage(self, *args, **kwargs)

    def get_text(self, option="text", *args, **kwargs):
        if option in {"dict", "rawdict"}:
            assert kwargs.get("flags") is not None
            assert not (kwargs["flags"] & fitz.TEXT_PRESERVE_IMAGES)
        return real_get_text(self, option, *args, **kwargs)

    monkeypatch.setattr(fitz.Page, "get_textpage", textpage)
    monkeypatch.setattr(fitz.Page, "get_text", get_text)
    for cls, methods in (
        (fitz.Document, ["extract_image"]),
        (fitz.Page, ["get_image_info", "get_pixmap", "get_images"]),
    ):
        for method in methods:
            monkeypatch.setattr(cls, method, _forbidden)
    monkeypatch.setattr(
        "anydoc2md.format_converters.adapters.inhouse.annotate_image_dimensions",
        _forbidden,
    )
    monkeypatch.setattr(
        "anydoc2md.format_converters._pdf_extract._extract_page_images", _forbidden
    )
    monkeypatch.setattr("requests.sessions.Session.request", _forbidden)

    api = run_full_tournament(
        illustrated_pdf, tmp_path / "staged", audit_mode="light", options=STRICT
    )
    assert api.winner == "inhouse"
    cli_path = tmp_path / "out"
    assert (
        main(
            [
                "convert",
                str(illustrated_pdf),
                "-o",
                str(cli_path),
                "--no-images",
                "--audit-mode",
                "light",
            ]
        )
        == 0
    )
    assert (cli_path / "index.md").read_bytes() == (
        api.winner_staging_dir / "index.md"
    ).read_bytes()
    assert "A meaningful caption" in (cli_path / "index.md").read_text()
    assert not list(cli_path.rglob("images"))
    assert (
        '"omitted_raster_placements"' in (cli_path / "omitted-visuals.json").read_text()
    )
    report = run_all(api.winner_staging_dir, illustrated_pdf, options=STRICT)
    assert (
        next(c.status for c in report.checks if c.name == "image_count_match")
        == "not_applicable"
    )


def test_incompatible_does_not_load_or_invoke_adapters(tmp_path, monkeypatch):
    source = tmp_path / "external.html"
    source.write_text('<img src="https://outside.invalid/example.png">')
    monkeypatch.setattr("requests.sessions.Session.request", _forbidden)
    assert (
        main(["convert", str(source), "-o", str(tmp_path / "out"), "--no-images"]) == 1
    )
    monkeypatch.setattr(runner, "_load_adapter", _forbidden)
    result = run_full_tournament(
        source, tmp_path / "stage", ["docling", "pandoc"], options=STRICT
    )
    assert result.winner is None
    assert {item.status for item in result.adapter_results} == {"incompatible"}


@pytest.mark.parametrize(
    "markdown",
    [
        "![x](diagram.png)",
        "![x][example]\n\n[example]: path.webp",
        "<IMG SRC='figure.jpg'>",
        '<picture><source srcset="a.png"></picture>',
        "![svg](data:image/svg+xml;base64,AAAA)",
        "[image](images/a%2Epng?x=1)",
        '<div style="background:url(example.png)">x</div>',
        '<video poster="a.png"></video>',
        '<audio src="clip"></audio>',
        '<input type="IMAGE" src="a">',
        "<canvas></canvas>",
    ],
)
def test_strict_validator_refuses_active_markup(markdown):
    assert image_markup(markdown)


def test_strict_validator_distinguishes_literal_examples_and_owned_paths(tmp_path):
    assert not image_markup(
        "Use `![x](foo.png)`, `<img src=a>`, or name it diagram.png.\n\n```html\n<img src=foo>\n```"
    )
    (tmp_path / "unexpected.bin").write_bytes(b"\xff")
    with pytest.raises(ValueError, match="Unexpected artifact"):
        validate_image_free(tmp_path)


def test_repeated_existing_and_concurrent_cli_destinations(illustrated_pdf, tmp_path):
    combined = ["convert", str(illustrated_pdf), "--no-images", "--audit-mode", "light"]
    old = tmp_path / "old"
    pdf_converter.convert(illustrated_pdf, old)
    (old / "user-note").write_text("untouched")
    assert main([*combined, "-o", str(old)]) == 2
    assert (old / "user-note").read_text() == "untouched" and list(
        (old / "images").iterdir()
    )
    shared = tmp_path / "shared"
    with ThreadPoolExecutor(2) as pool:
        assert sorted(
            pool.map(lambda _: main([*combined, "-o", str(shared)]), range(2))
        ) == [0, 2]
    assert main([*combined, "-o", str(shared)]) == 2
    assert (shared / "index.md").is_file() and not (shared / "images").exists()


def test_late_worker_is_a_different_job(illustrated_pdf, tmp_path, monkeypatch):
    adapter = runner._load_adapter("inhouse")
    original = adapter.run
    release, finished = Event(), Event()

    def delayed(source, directory, **kwargs):
        release.wait(5)
        (directory / "index.md").write_text('<img src="contaminated.png">')
        finished.set()

    monkeypatch.setattr(runner, "_THREAD_GRACE_S", 0.015)
    monkeypatch.setattr(adapter, "run", delayed)
    root = tmp_path / "staging"
    try:
        timed_out = run_full_tournament(
            illustrated_pdf, root, timeout_s=0, options=STRICT
        )
        assert (
            timed_out.winner is None
            and timed_out.adapter_results[0].status == "timeout"
        )
        monkeypatch.setattr(adapter, "run", original)
        current = run_full_tournament(
            illustrated_pdf, root, audit_mode="light", options=STRICT
        )
        assert current.winner == "inhouse"
    finally:
        release.set()
        assert finished.wait(2)
    assert "contaminated" not in (current.winner_staging_dir / "index.md").read_text()


def test_interrupted_publish_can_retry_without_partial_output(
    illustrated_pdf, tmp_path, monkeypatch
):
    out = tmp_path / "result"

    def interrupted(source, target):
        raise OSError("interrupted before atomic rename")

    args = ["convert", str(illustrated_pdf), "--no-images", "-o", str(out)]
    with monkeypatch.context() as patch:
        patch.setattr("anydoc2md.isolated_conversion.publish_directory", interrupted)
        assert main(args) == 2
    assert not out.exists()
    assert main(args) == 0 and (out / "index.md").is_file()


def test_publish_does_not_replace_empty_directory_created_after_preflight(
    illustrated_pdf,
    tmp_path,
    monkeypatch,
):
    from anydoc2md import isolated_conversion

    publish = isolated_conversion.publish_directory
    out = tmp_path / "race"
    identities = []

    def raced(source, target):
        target.mkdir()
        identities.append(target.stat().st_ino)
        publish(source, target)

    monkeypatch.setattr(isolated_conversion, "publish_directory", raced)
    assert main(["convert", str(illustrated_pdf), "-o", str(out), "--no-images"]) == 2
    assert identities == [out.stat().st_ino] and not list(out.iterdir())


@pytest.mark.parametrize(
    "flags",
    [
        ["--scientific"],
        ["--no-images", "--scientific", "--audit-mode", "auto"],
        ["--no-images", "--paragraph-repair", "auto"],
        ["--no-images", "--project-dir", "."],
    ],
)
def test_invalid_opt_in_options_create_no_destination(illustrated_pdf, tmp_path, flags):
    out = tmp_path / "out"
    assert main(["convert", str(illustrated_pdf), "-o", str(out), *flags]) == 2
    assert not out.exists()
