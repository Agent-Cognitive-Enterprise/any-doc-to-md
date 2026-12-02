"""Font resource decoding cannot inflate a font beyond its outline budget."""

import zlib
from unittest.mock import Mock

import pytest

from anydoc2md.format_converters import _pdf_outline_fonts as fonts


@pytest.mark.parametrize(
    ("case", "reads", "result"),
    [("valid", True, b"font"), ("expands", True, None),
     ("encoded", False, None), ("wrong-filter", False, None)],
)
def test_decode_font_refuses_unsupported_or_oversized_streams(monkeypatch, case, reads, result):
    monkeypatch.setattr(fonts, "MAX_FONT_BYTES", 64)
    data = zlib.compress(b"x" * 16000 if case == "expands" else b"font")
    keys = {
        "Length": ("int", str(100 if case == "encoded" else len(data))),
        "Filter": ("name", "/ASCII85Decode" if case == "wrong-filter" else "/FlateDecode"),
        "DecodeParms": ("null", "null"),
    }
    document = Mock(xref_get_key=lambda ref, key: keys[key])
    document.xref_stream_raw.return_value = data
    assert fonts._decode_font(document, 1) == result
    assert document.xref_stream_raw.called is reads


def test_uncomparable_embedded_sibling_prevents_claiming_font_uniqueness(monkeypatch):
    page = Mock()
    page.get_fonts.return_value = [(5, "cff"), (6, "cff")]
    monkeypatch.setattr(fonts, "_font_stream", lambda doc, xref: xref + 10)
    monkeypatch.setattr(fonts, "_decode_font", lambda doc, ref: b"font" if ref == 15 else None)
    assert fonts.page_fonts(page) == {}
