"""Extract bounded native radical contours through MuPDF's text paint device."""

import hashlib
import json
from collections import defaultdict
from math import isfinite
from platform import libc_ver, machine, system

import fitz

try:
    import pymupdf
except ImportError:  # Older fitz-only installations have no native outline lane.
    pymupdf = None

from anydoc2md.format_converters._pdf_outline_contact import (
    bounds,
    contour_segments,
    may_overlap,
    stroke_contact,
)
from anydoc2md.format_converters._pdf_outline_fonts import MAX_FONT_BYTES, page_fonts
from anydoc2md.format_converters._pdf_visibility import contains, overlap
from anydoc2md.scientific_budget import ScientificBudget

_MAX_COMMANDS = 256
_MAX_GLYPHS = 80
_MAX_RECHECK_GLYPHS = 2000
_QUALIFIED_BINDINGS = {"1.27.2.2", "1.27.2.3"}
_ROOT = 0x221A
_m = getattr(fitz, "mupdf", None)
_device_base = getattr(pymupdf, "JM_new_texttrace_device", None)
_walker_base = getattr(_m, "FzPathWalker2", None)


class _Walker(_walker_base or object):
    def __init__(self):
        super().__init__()
        self.use_virtual_moveto()
        self.use_virtual_lineto()
        self.use_virtual_curveto()
        self.use_virtual_closepath()
        self.items = []

    def _add(self, *command):
        if len(self.items) <= _MAX_COMMANDS:
            self.items.append(command)

    def moveto(self, _, x, y):
        self._add("m", x, y)

    def lineto(self, _, x, y):
        self._add("l", x, y)

    def curveto(self, _, x1, y1, x2, y2, x3, y3):
        self._add("c", x1, y1, x2, y2, x3, y3)

    def closepath(self, _):
        self._add("z")


class _Device(_device_base or object):
    def __init__(self, log, fonts, work, cookie):
        super().__init__([])
        self.log = log
        self.fonts = fonts
        self.roots = {}
        self.same_operation = {}
        self.rechecked = defaultdict(list)
        self.recheck_count = 0
        self.axis_aligned_strokes = set()
        self.unsupported = False
        self.work = work
        self.cookie = cookie

    def _refuse(self):
        self.unsupported = True
        self.cookie.set_abort()

    def stroke_path(self, *args):
        matrix = args[3]
        if matrix.b == matrix.c == 0:
            self.axis_aligned_strokes.add(self.seqno)
        super().stroke_path(*args)

    def stroke_text(self, *args):
        head = args[1].head
        while head:
            span = _m.FzTextSpan(head)
            self.work -= span.m_internal.len
            if self.work < 0 or (self.roots and span.font().m_internal.t3procs):
                self._refuse()
                return
            head = head.next
        super().stroke_text(*args)

    def fill_text(self, ctx, text, ctm, colorspace, color, alpha, params):
        if self.seqno >= len(self.log):
            self._refuse()
            return
        kind, paint_box = self.log[self.seqno]
        if kind != "fill-text":
            self._refuse()
            return
        inspect_later = any(
            seq < self.seqno and overlap(box, paint_box)
            for seq, box, *_ in self.roots.values()
        )
        head = text.head
        while head and not self.unsupported:
            self._visit_span(_m.FzTextSpan(head), _m.FzMatrix(ctm), inspect_later)
            head = head.next
        self.seqno += 1

    def _visit_span(self, span, ctm, inspect_later):
        font = span.font()
        count = span.m_internal.len
        self.work -= count
        # Type 3 charprocs can paint outside advertised glyph bounds.
        if self.work < 0 or (self.roots and font.m_internal.t3procs):
            self._refuse()
            return
        trm = span.trm()
        for i in range(count):
            char = span.items(i)
            inspect_glyph = inspect_later or bool(self.same_operation.get(self.seqno))
            if inspect_glyph and char.gid < 0:
                self._refuse()
                return
            if char.gid < 0 or not (inspect_glyph or char.ucs == _ROOT):
                continue
            trm.e, trm.f = char.x, char.y
            matrix = _m.fz_concat(trm, ctm)
            if inspect_glyph:
                self.recheck_count += 1
                if self.recheck_count > _MAX_RECHECK_GLYPHS:
                    self._refuse()
                    return
                rect = _m.fz_bound_glyph(font, char.gid, matrix)
                box = (rect.x0, rect.y0, rect.x1, rect.y1)
                if not all(isfinite(n) for n in box) or box[0] > box[2] or box[1] > box[3]:
                    self._refuse()
                    return
                self.rechecked[self.seqno].append(box)
            if char.ucs == _ROOT:
                self._root(font, char.gid, matrix)

    def _root(self, font, gid, matrix):
        if len(self.roots) >= _MAX_GLYPHS:
            self._refuse()
            return
        f = font.m_internal
        if (
            not f.buffer
            or f.t3procs
            or not f.flags.embed
            or f.flags.ft_substitute
            or f.flags.fake_bold
            or f.flags.fake_italic
        ):
            return
        data = _m.ll_fz_buffer_storage_memoryview(f.buffer, False)
        if len(data) > MAX_FONT_BYTES:
            return
        digest = hashlib.sha256(data).hexdigest()
        matching = self.fonts.get(digest, ())
        if len(matching) != 1:
            return
        path = _m.fz_outline_glyph(font, gid, matrix)
        if not path.m_internal:
            return
        walker = _Walker()
        path.fz_walk_path(walker, walker.m_internal)
        segments = (
            contour_segments(walker.items) if len(walker.items) <= _MAX_COMMANDS else ()
        )
        if not segments:
            return
        coords = (matrix.a, matrix.b, matrix.c, matrix.d, matrix.e, matrix.f)
        key = self.seqno, gid, round(matrix.e, 2), round(matrix.f, 2)
        if key in self.roots:
            self._refuse()
            return
        self.same_operation.setdefault(self.seqno, {})[key] = len(
            self.rechecked[self.seqno]
        )
        self.roots[key] = (
            self.seqno,
            bounds(segments),
            segments,
            {
                "font_xref": matching[0],
                "font_sha256": digest,
                "glyph_id": gid,
                "paint_seqno": self.seqno,
                "transform": coords,
                "contour_sha256": hashlib.sha256(
                    json.dumps(walker.items).encode()
                ).hexdigest(),
            },
        )


def outline_binding_supported():
    version = getattr(fitz, "VersionBind", None)
    if version not in _QUALIFIED_BINDINGS or not (_device_base and _walker_base):
        return False
    return version != "1.27.2.3" or _qualified_new_binding_platform()


def _qualified_new_binding_platform():
    # Slice 7 compared only the glibc manylinux_2_28 x86_64 wheel.
    return system() == "Linux" and machine() == "x86_64" and libc_ver()[0] == "glibc"


def capture_radicals(page, log, drawings, traces, budget=None):
    """Bind one eligible later stroke to each unoccluded, traced native sign."""
    remaining = (budget or ScientificBudget()).page_items - len(log)
    if not outline_binding_supported() or page.rotation or remaining <= 0:
        return {}
    try:
        fonts = page_fonts(page)
        if not fonts:
            return {}
        cookie = _m.FzCookie()
        device = _Device(log, fonts, remaining, cookie)
        try:
            _m.fz_run_page(page.this, device, _m.FzMatrix(), cookie)
        finally:
            _m.fz_close_device(device)
    except (AttributeError, IndexError, OverflowError, RuntimeError, TypeError, ValueError):
        return {}
    if device.unsupported or device.seqno != len(log):
        return {}
    traced = {
        (trace["seqno"], gid, round(x, 2), round(y, 2))
        for trace in traces
        if trace["type"] == 0
        and trace["opacity"] == 1
        and trace["color"]
        and max(trace["color"]) <= 0.15
        for ucs, gid, (x, y), _ in trace["chars"]
        if ucs == _ROOT
    }
    crop = (0, 0, page.cropbox.width, page.cropbox.height)
    approved = {}
    for key, (seq, box, segments, evidence) in device.roots.items():
        if key not in traced or not contains(crop, box):
            continue
        following = device.rechecked[seq][device.same_operation[seq][key] :]
        if any(may_overlap(segments, painted) for painted in following):
            continue
        joins = [
            (drawing["seqno"], point, drawing["width"])
            for drawing in drawings
            if drawing["seqno"] > seq
            and drawing["seqno"] in device.axis_aligned_strokes
            and _solid_span_matches_log(drawing, log)
            and (point := stroke_contact(segments, drawing)) is not None
        ]
        if len(joins) != 1:
            continue
        join, point, width = joins[0]
        if any(
            _obscures(device, segments, box, later)
            for later in range(seq + 1, len(log))
            if later != join
        ):
            continue
        approved[(seq, *key[2:])] = (
            box,
            evidence
            | {"vinculum_seqno": join, "contact": point, "stroke_width": width},
        )
    return approved


def _solid_span_matches_log(drawing, log):
    seq, width = drawing["seqno"], drawing["width"]
    if drawing["type"] != "s" or not width or not 0 <= seq < len(log):
        return False
    kind, paint = log[seq]
    x0, y0, x1, y1 = drawing["bbox"]
    return (
        kind == "stroke-path"
        and paint[0] <= x0 < x1 <= paint[2]
        and abs(paint[1] - (y0 - width / 2)) < 0.002
        and abs(paint[3] - (y1 + width / 2)) < 0.002
    )


def _obscures(device, segments, sign, seq):
    kind, bbox = device.log[seq]
    if kind == "ignore-text" or not overlap(sign, bbox):
        return False
    if kind == "fill-text" and seq in device.rechecked:
        return any(may_overlap(segments, box) for box in device.rechecked[seq])
    return True
