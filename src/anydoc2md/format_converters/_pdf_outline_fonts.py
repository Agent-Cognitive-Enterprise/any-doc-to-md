"""Match loaded native fonts to bounded, supported PDF font streams."""

import hashlib
import zlib
from collections import defaultdict

MAX_FONT_BYTES = 2 * 1024**2


def _xref(document, owner, key):
    kind, value = document.xref_get_key(owner, key)
    return int(value.split()[0]) if kind == "xref" else None


def _font_stream(document, xref):
    if document.xref_get_key(xref, "Subtype") == ("name", "/Type0"):
        kind, value = document.xref_get_key(xref, "DescendantFonts")
        parts = value.strip("[]").split()
        if kind != "array" or len(parts) != 3 or parts[2] != "R":
            raise ValueError("Unsupported native outline descendant font")
        xref = int(parts[0])
    kind, descriptor = document.xref_get_key(xref, "FontDescriptor")
    if kind == "null":
        return None
    if kind != "xref":
        raise ValueError("Unsupported native outline font descriptor")
    descriptor = int(descriptor.split()[0])
    refs = [
        ref for key in ("FontFile", "FontFile2", "FontFile3")
        if (ref := _xref(document, descriptor, key)) is not None
    ]
    if len(refs) > 1:
        raise ValueError("Ambiguous native outline font stream")
    return refs[0] if refs else None


def _decode_font(document, ref):
    kind, length = document.xref_get_key(ref, "Length")
    if kind != "int" or not 0 < int(length) <= MAX_FONT_BYTES:
        return None
    filters = document.xref_get_key(ref, "Filter")
    if filters not in {("null", "null"), ("name", "/FlateDecode")}:
        return None
    if document.xref_get_key(ref, "DecodeParms")[0] != "null":
        return None
    raw = document.xref_stream_raw(ref)
    if raw is None or len(raw) != int(length):
        return None
    if filters[0] == "null":
        return raw
    inflater = zlib.decompressobj()
    try:
        data = inflater.decompress(raw, MAX_FONT_BYTES + 1)
    except zlib.error:
        return None
    if not inflater.eof or inflater.unused_data or len(data) > MAX_FONT_BYTES:
        return None
    return data


def page_fonts(page):
    resources = page.get_fonts(full=True)
    fonts = defaultdict(list)
    if len(resources) > 64:
        return fonts
    document = page.parent
    for xref in sorted({r[0] for r in resources if r[0] > 0}):
        ref = _font_stream(document, xref)
        if ref is None:
            continue
        # Skipping a font whose bytes cannot be compared could turn a
        # duplicate program into a falsely unique PDF font identity.
        blob = _decode_font(document, ref)
        if not blob:
            return {}
        fonts[hashlib.sha256(blob).hexdigest()].append(xref)
    return fonts
