"""Encoded-media guard for strict receipts: alignment-independent, URL-safe."""

import base64
import json

import fitz
import pytest

from anydoc2md.cli import main
from anydoc2md.output_qa.strict_media import has_encoded_media
from anydoc2md.output_qa.strict_sidecars import _unsafe_field


def _png() -> bytes:
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 1, 1), 0)
    pixmap.clear_with(255)  # deterministic bytes and stable test IDs
    return pixmap.tobytes("png")


_PNG64 = base64.b64encode(_png()).decode()


def _encoded(data: bytes) -> str:
    return base64.b64encode(data).decode()


def _wrapped(text: str, width: int = 76) -> str:
    return "\r\n".join(text[i : i + width] for i in range(0, len(text), width))


@pytest.mark.parametrize(
    "text",
    [
        _PNG64,
        "x" + _PNG64,
        "ab" + _PNG64,
        "abc" + _PNG64,
        "hello" + _PNG64,
        "a" * 700 + _PNG64,
        "x" + _PNG64 + "=",
        _PNG64[:20] + "A" + _PNG64[20:],
        "see." + _PNG64,
        "z" + base64.urlsafe_b64encode(_png()).decode(),
        _PNG64[:5] + "=" + _PNG64[5:],
        _PNG64[:5] + "\n" + _PNG64[5:],
        " ".join(_PNG64[i : i + 4] for i in range(0, len(_PNG64), 4)),
        _wrapped("x" * 70 + _PNG64),
        "data:application/octet-stream;base64," + _PNG64,
        "DATA:text/plain;BASE64,SGVsbG8=",
        "data:text/plain;charset=utf-8;base64,AAAA",
        "(data:;base64,AAAA)",
        "data:text/plain;x=" + "a" * 200 + ";base64,AAAA",
        _PNG64[:5] + "\r\n " + _PNG64[5:],
        _PNG64[:5] + "===" + _PNG64[5:],
        "q" + _encoded(b'<SVG xmlns="http://www.w3.org/2000/svg"/>'),
        "k" + _encoded(b"\xff\xd8\xff\xe0\x00\x10JFIF\x00"),
        "k" + _encoded(b"\xff\xd8\xff\xff\xe0\x00\x10JFIF"),
        "mm" + _encoded(b"GIF89a\x01\x00\x01\x00"),
        _encoded(b"..%PDF-1.7\n"),
        "r" + _encoded(b"RIFF\x10\x00\x00\x00WEBPVP8 "),
    ],
)
def test_encoded_media_is_found_at_any_alignment(text):
    assert has_encoded_media(text)


@pytest.mark.parametrize(
    "text",
    [
        "https://www.who.int/publications/guidelines-for-drinking-water-quality-"
        "fourth-edition-incorporating-the-first-addendum",
        "assets/" + "technical-notes_" * 10,
        "/home/alice/research/projects/field-manuals/water-treatment/source_documents",
        "QKsomethinglongword1",
        "data: 12 samples were collected",
        "data: 12 samples, then; base64, nothing",
        # Header longer than the 256-character data-URI lookback.
        "data:text/plain;x=" + "a" * 300 + ";base64,AAAA",
        # Prose and other schemes are not data URIs; payloads are token-scanned.
        "see data: below; base64, hex and others",
        "metadata: x; Base64, y",
        "xdata:;base64,AAAA",
        "DATA:text/plain ; base64 ,SGVsbG8=",
        "The source text remains visible and provides an ordinary test document.\n"
        "Measurements and observations are preserved without illustration assets.",
        "1-(2-chloroethyl)-3-cyclohexyl-1-nitrosourea",
        "0123456789abcdef" * 4,
        "a" * 4096,
    ],
)
def test_ordinary_text_is_not_encoded_media(text):
    assert not has_encoded_media(text)


def test_split_payload_in_a_field_name_is_refused():
    assert _unsafe_field({_PNG64[:5] + "=" + _PNG64[5:]: 1}) == "$ (field name)"


def test_strict_cli_refuses_prefixed_encoded_png_in_furniture_receipt(tmp_path):
    source = tmp_path / "payload.pdf"
    with fitz.open() as doc:
        for _ in range(8):
            page = doc.new_page()
            page.insert_text(
                (50, 200),
                "The document contains an ordinary source paragraph for native conversion.\n"
                "Consistent sampling should retain complete body text during strict extraction.\n"
                "This longer passage separates ordinary content from repeated footer furniture.",
                fontsize=9,
            )
            page.insert_text((20, 810), "x" + _PNG64, fontsize=5)
        doc.save(source)
    out = tmp_path / "out"
    assert main(["convert", str(source), "-o", str(out), "--no-images"]) == 1
    assert not (out / "index.md").exists()
    (adapter,) = json.loads((out / "anydoc2md-result.json").read_bytes())[
        "adapter_results"
    ]
    assert adapter["error_message"].startswith(
        "Invalid strict sidecar: removed-blocks.json at $[0].text"
    )
