"""Actual embedded-font controls for radical contact and paint ownership."""

import hashlib
import json
import os
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import fitz
import pytest

from anydoc2md.format_converters._pdf_glyph_outlines import outline_binding_supported
from anydoc2md.format_converters import _pdf_glyph_outlines as native
from anydoc2md.scientific_budget import ScientificBudget
from anydoc2md.format_converters._pdf_scientific_geometry import (
    GeometrySelection,
    iter_geometry,
)

from .test_scientific_fraction import _glyph, _run, _write_reference


REQUIRE_NATIVE_OUTLINE = "ADTM_REQUIRE_NATIVE_OUTLINE"


@pytest.fixture
def qualified_binding():
    _require_qualified_binding()


def _require_qualified_binding():
    """Skip on other bindings by default; qualification runs set the variable to fail."""
    if outline_binding_supported():
        return
    message = (
        "Native outline evidence requires a qualified PyMuPDF binding with its native device "
        f"and path walker; found {getattr(fitz, 'VersionBind', None)}, "
        f"device={bool(native._device_base)}, walker={bool(native._walker_base)}"
    )
    if os.environ.get(REQUIRE_NATIVE_OUTLINE) == "1":
        pytest.fail(message)
    pytest.skip(message)


def _embedded_pdf(tmp_path, case):
    source = tmp_path / "embedded.pdf"
    scaled = case == "transformed"
    x = 30 if scaled else 28
    with fitz.open() as doc:
        page = doc.new_page(width=105, height=90)
        page.insert_font(fontname="Root", fontbuffer=fitz.Font("Symbol").buffer)
        origin = fitz.Point(20, 50)
        page.insert_text(
            origin,
            "\u221a",
            fontname="Root",
            fontsize=16,
            morph=(origin, fitz.Matrix(1.25, 1)) if scaled else None,
        )
        left = x + 0.5 if case == "detached" else x
        skew = (fitz.Point(left, 35.5), fitz.Matrix(1, 0, 1, 1, 0, 0))
        page.draw_line(
            (left, 35.5), (x + 7, 35.5), width=0.4,
            morph=skew if case == "skewed-rule" else None,
        )
        if case == "competing":
            page.draw_line((x, 35.5), (x + 7, 35.5), width=0.4)
        if case == "covered":
            page.draw_rect((23, 44, 26, 51), color=None, fill=(1, 1, 1))
        page.insert_text((x + 0.8, 46), "x", fontsize=9)
        if case == "type3":
            _append_type3(page)
        doc.save(source)
    structure = {
        "kind": "radical",
        "sign_bbox": [19, 35, x + 0.4, 52],
        "degree": None,
        "index_bbox": None,
        "bar_bbox": [left, 35.5, x + 7, 35.5],
        "radicand": _glyph("x", [x - 1, 39, x + 8, 48]),
    }
    reference = _write_reference(
        tmp_path, source, structure, "\u221ax", [18, 33, x + 8, 53]
    )
    data = json.loads(reference.read_bytes())
    data["witnesses"][0]["structure"].update(
        kind="radical", contract="scientific-radical-reference-1"
    )
    reference.write_text(json.dumps(data), encoding="utf-8")
    return source, reference


def _append_type3(page):
    doc = page.parent
    stream, font, proc = [doc.get_new_xref() for _ in range(3)]
    doc.update_object(proc, "<<>>")
    doc.update_stream(proc, b"500 0 d0 1 g -6000 1000 200 700 re f")
    doc.update_object(font, f"""
        << /Type /Font /Subtype /Type3 /FontBBox [0 0 500 500]
           /FontMatrix [.001 0 0 .001 0 0] /CharProcs << /A {proc} 0 R >>
           /Encoding << /Type /Encoding /Differences [65 /A] >>
           /FirstChar 65 /LastChar 65 /Widths [500] /Resources <<>> >>
    """)
    resources = int(doc.xref_get_key(page.xref, "Resources")[1].split()[0])
    doc.xref_set_key(resources, "Font/T3", f"{font} 0 R")
    doc.update_object(stream, "<<>>")
    # FontBBox claims a far-away glyph, but MuPDF bounds Type 3 glyphs by
    # running the charproc, so the logged paint already covers the sign.
    doc.update_stream(stream, b"BT /T3 10 Tf 1 0 0 1 84 27 Tm (A) Tj ET")
    contents = " ".join(f"{ref} 0 R" for ref in page.get_contents())
    doc.xref_set_key(page.xref, "Contents", f"[{contents} {stream} 0 R]")


@pytest.mark.parametrize(
    "case", ["joined", "detached", "competing", "covered", "transformed", "skewed-rule"]
)
@pytest.mark.usefixtures("qualified_binding")
def test_native_embedded_outline_and_stage_replay(tmp_path, case):
    source, reference = _embedded_pdf(tmp_path, case)
    geometry = next(iter_geometry(source, selection=GeometrySelection(outline_pages={1})))
    (sign,) = _signs(geometry)
    quality = _run(tmp_path, source, reference)
    (check,) = quality["reference_checks"]
    assert check["mapping"] == check["literal"] == "PASS"
    if case not in {"joined", "transformed"}:
        assert "outline_evidence" not in sign
        assert check["structural"] == "NOT VERIFIED"
        assert check["reconstruction"] is None
        return
    assert check["structural"] == "PASS"
    reconstruction = check["reconstruction"]
    assert reconstruction["expression"] == r"$\sqrt{x}$"
    outline = reconstruction["tree"]["outline"]
    assert outline["transform"] == [
        20 if case == "transformed" else 16,
        0,
        0,
        -16,
        20,
        50,
    ]
    assert outline["paint_seqno"] == 0 and outline["vinculum_seqno"] == 1
    assert sign["outline_evidence"]["contour_sha256"] == outline["contour_sha256"]


def _signs(geometry):
    return [
        ch
        for block in geometry["blocks"]
        for line in block["lines"]
        for span in line["spans"]
        for ch in span["chars"]
        if ch["c"] == "\u221a"
    ]


@pytest.mark.usefixtures("qualified_binding")
def test_later_glyph_in_same_text_operation_blocks_contact(tmp_path):
    source = tmp_path / "same-operation.pdf"
    font = fitz.Font("Symbol")
    with fitz.open() as doc:
        page = doc.new_page(width=105, height=90)
        page.insert_font(fontname="Root", fontbuffer=font.buffer)
        page.insert_text((20, 50), "\u221a", fontname="Root", fontsize=16)
        (stream,) = page.get_contents()
        original = doc.xref_stream(stream)
        glyph = font.has_glyph(ord("3"))
        assert glyph > 0
        extra = f"1 0 0 1 22 40 Tm <{glyph:04x}> Tj\nET".encode()
        doc.update_stream(stream, original.replace(b"ET", extra))
        page.draw_line((28, 35.5), (35, 35.5), width=0.4)
        doc.save(source)
    geometry = next(iter_geometry(source, selection=GeometrySelection(outline_pages={1})))
    signs = [
        t for t in geometry["text_paint"] if any(c[0] == 0x221A for c in t["chars"])
    ]
    assert len(signs) == 1 and len(signs[0]["chars"]) == 2
    (sign,) = _signs(geometry)
    assert "outline_evidence" not in sign


@pytest.mark.usefixtures("qualified_binding")
def test_later_type3_paint_over_sign_blocks_contact(tmp_path):
    source, _ = _embedded_pdf(tmp_path, "type3")
    geometry = next(iter_geometry(source, selection=GeometrySelection(outline_pages={1})))
    assert any(c[0] == ord("A") for t in geometry["text_paint"] for c in t["chars"])
    (sign,) = _signs(geometry)
    assert "outline_evidence" not in sign


@pytest.mark.usefixtures("qualified_binding")
def test_type3_gate_refuses_even_when_glyph_bounds_miss_the_sign(tmp_path, monkeypatch):
    # Isolates the Type 3 rule: with misreported Type 3 bounds the generic
    # contour-overlap check alone would clear the sign.
    source, _ = _embedded_pdf(tmp_path, "type3")
    bound, bounded_type3, refused = native._m.fz_bound_glyph, [], []

    def misreported(font, gid, matrix):
        if font.m_internal.t3procs:
            bounded_type3.append(gid)
            return native._m.FzRect(90, 0, 91, 1)
        return bound(font, gid, matrix)

    refuse = native._Device._refuse
    monkeypatch.setattr(native._m, "fz_bound_glyph", misreported)
    monkeypatch.setattr(
        native._Device, "_refuse", lambda self: (refused.append(self.seqno), refuse(self))
    )
    (sign,) = _signs(next(iter_geometry(source, selection=GeometrySelection(outline_pages={1}))))
    assert "outline_evidence" not in sign
    assert refused == [3] and bounded_type3 == []


@pytest.mark.usefixtures("qualified_binding")
def test_unknown_glyph_in_overlapping_fill_aborts_native_inspection():
    cookie = native._m.FzCookie()
    device = native._Device([], {}, 10, cookie)
    font = SimpleNamespace(m_internal=SimpleNamespace(t3procs=None))
    span = SimpleNamespace(
        font=lambda: font, trm=lambda: None, m_internal=SimpleNamespace(len=2),
        items=Mock(return_value=SimpleNamespace(gid=-1)),
    )
    device._visit_span(span, None, inspect_later=True)
    assert device.unsupported and cookie.abort()
    span.items.assert_called_once_with(0)


@pytest.mark.usefixtures("qualified_binding")
def test_native_pass_respects_budget_and_closes_failed_device(monkeypatch):
    log = [("fill-text", (0, 0, 1, 1))]
    page = SimpleNamespace(rotation=0, this=None)
    fonts = Mock(return_value={"digest": [1]})
    monkeypatch.setattr(native, "page_fonts", fonts)
    assert native.capture_radicals(page, log, [], [], ScientificBudget(page_items=1)) == {}
    fonts.assert_not_called()
    for error in (IndexError, OverflowError):
        monkeypatch.setattr(native._m, "fz_run_page", Mock(side_effect=error))
        close = Mock()
        monkeypatch.setattr(native._m, "fz_close_device", close)
        assert native.capture_radicals(page, log, [], []) == {}
        close.assert_called_once()


@pytest.mark.parametrize(("required", "outcome"), [(None, pytest.skip.Exception), ("1", pytest.fail.Exception)])
def test_binding_drift_skips_by_default_and_fails_when_required(monkeypatch, required, outcome):
    monkeypatch.setattr(fitz, "VersionBind", "0.0.0")
    if required is None:
        monkeypatch.delenv(REQUIRE_NATIVE_OUTLINE, raising=False)
    else:
        monkeypatch.setenv(REQUIRE_NATIVE_OUTLINE, required)
    with pytest.raises(outcome, match=r"requires a qualified PyMuPDF binding .*found 0\.0\.0"):
        _require_qualified_binding()


@pytest.mark.parametrize(("version", "qualified"), [
    ("1.27.2.2", True), ("1.27.2.3", True),
    ("1.27.2.1", False), ("1.27.2.4", False), ("1.27.2.30", False),
])
def test_native_outline_binding_allowlist_is_exact(monkeypatch, version, qualified):
    monkeypatch.setattr(fitz, "VersionBind", version)
    monkeypatch.setattr(native, "_device_base", object())
    monkeypatch.setattr(native, "_walker_base", object())
    monkeypatch.setattr(native, "system", lambda: "Linux")
    monkeypatch.setattr(native, "machine", lambda: "x86_64")
    monkeypatch.setattr(native, "libc_ver", lambda: ("glibc", "2.39"))
    assert outline_binding_supported() is qualified


@pytest.mark.parametrize(("system", "machine", "libc", "qualified"), [
    ("Linux", "x86_64", "glibc", True), ("Linux", "aarch64", "glibc", False),
    ("Linux", "x86_64", "", False),  # musl reports no glibc; only manylinux was compared.
    ("Darwin", "arm64", "", False), ("Windows", "AMD64", "", False),
    ("Darwin", "x86_64", "", False),
])
def test_new_outline_binding_is_platform_scoped(monkeypatch, system, machine, libc, qualified):
    monkeypatch.setattr(native, "_device_base", object())
    monkeypatch.setattr(native, "_walker_base", object())
    monkeypatch.setattr(native, "system", lambda: system)
    monkeypatch.setattr(native, "machine", lambda: machine)
    monkeypatch.setattr(native, "libc_ver", lambda: (libc, "2.39" if libc else ""))
    monkeypatch.setattr(fitz, "VersionBind", "1.27.2.3")
    assert outline_binding_supported() is qualified
    monkeypatch.setattr(fitz, "VersionBind", "1.27.2.2")
    assert outline_binding_supported()


def test_unsupported_binding_withholds_outline(monkeypatch, tmp_path):
    source, _ = _embedded_pdf(tmp_path, "joined")
    monkeypatch.setattr(fitz, "VersionBind", "0.0.0")
    assert not outline_binding_supported()
    geometry = next(iter_geometry(source, selection=GeometrySelection(outline_pages={1})))
    (sign,) = _signs(geometry)
    assert "outline_evidence" not in sign


def test_fitz_only_installation_can_import_conversion():
    script = """
import builtins
import fitz

fitz.VersionBind = "legacy"
original_import = builtins.__import__

def old_installation(name, *args, **kwargs):
    if name == "pymupdf":
        raise ModuleNotFoundError(name)
    return original_import(name, *args, **kwargs)

builtins.__import__ = old_installation
from anydoc2md import isolated_conversion
from anydoc2md.format_converters import _pdf_glyph_outlines

assert isolated_conversion
assert not _pdf_glyph_outlines.outline_binding_supported()
"""
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.usefixtures("qualified_binding")
@pytest.mark.parametrize(
    ("earlier_root", "type3", "refused"),
    [(True, True, True), (True, False, False), (False, True, False)],
)
def test_type3_stroke_text_refuses_only_after_a_sign(monkeypatch, earlier_root, type3, refused):
    # stroke_text never reaches _visit_span; it needs its own Type 3 gate.
    # Type 3 text painted before any sign lies beneath it and must not refuse.
    cookie = native._m.FzCookie()
    device = native._Device([], {}, 10, cookie)
    device.roots = {"earlier-root": ()} if earlier_root else {}
    parent = Mock()
    monkeypatch.setattr(native._device_base, "stroke_text", parent)
    monkeypatch.setattr(native._m, "FzTextSpan", lambda head: head)
    font = SimpleNamespace(m_internal=SimpleNamespace(t3procs=object() if type3 else None))
    span = SimpleNamespace(font=lambda: font, m_internal=SimpleNamespace(len=1), next=None)
    device.stroke_text(None, SimpleNamespace(head=span))
    assert device.unsupported is refused and bool(cookie.abort()) is refused
    assert parent.called is not refused


@pytest.mark.usefixtures("qualified_binding")
def test_type3_fill_text_before_any_sign_does_not_refuse():
    cookie = native._m.FzCookie()
    device = native._Device([], {}, 10, cookie)
    font = SimpleNamespace(m_internal=SimpleNamespace(t3procs=object()))
    span = SimpleNamespace(
        font=lambda: font, trm=lambda: None, m_internal=SimpleNamespace(len=1),
        items=Mock(return_value=SimpleNamespace(gid=7, ucs=ord("A"))),
    )
    device._visit_span(span, None, inspect_later=False)
    assert not device.unsupported and not cookie.abort()
    span.items.assert_called_once_with(0)


@pytest.mark.usefixtures("qualified_binding")
@pytest.mark.parametrize("type3", [False, True])
def test_type3_sign_is_never_a_root_candidate(monkeypatch, type3):
    # The non-Type 3 run is the positive control: the same fake font and
    # contour would otherwise become a candidate.
    program = b"font"
    device = native._Device([], {hashlib.sha256(program).hexdigest(): [5]}, 10, native._m.FzCookie())
    monkeypatch.setattr(native._m, "ll_fz_buffer_storage_memoryview", lambda *_: program)

    def walk(walker, _):
        walker.moveto(None, 0, 0)
        walker.lineto(None, 1, 0)
        walker.lineto(None, 1, 1)
        walker.closepath(None)

    path = SimpleNamespace(m_internal=True, fz_walk_path=walk)
    monkeypatch.setattr(native._m, "fz_outline_glyph", lambda *_: path)
    flags = SimpleNamespace(embed=True, ft_substitute=False, fake_bold=False, fake_italic=False)
    font = SimpleNamespace(
        m_internal=SimpleNamespace(buffer=True, t3procs=object() if type3 else None, flags=flags)
    )
    matrix = SimpleNamespace(a=1, b=0, c=0, d=1, e=0, f=0)
    device._root(font, 3, matrix)
    assert bool(device.roots) is not type3 and not device.unsupported
