"""Recognize encoded media in strict receipt strings (not a steganography guard)."""

import binascii
import re

_DATA_MEDIA = re.compile(
    r"(?<![A-Za-z])data\s*:\s*(?:image/|audio/|video/|application/pdf)", re.I
)
# Any base64 data URI is an embedded payload, whatever media type or
# parameters (RFC 2397 ``;charset=...``) precede ``;base64,``. RFC 2397
# headers contain no whitespace, so the header must run unbroken from
# ``data:`` to the mark; prose such as "data: below; base64, ..." is not one.
_BASE64_MARK = re.compile(r";base64,", re.I)
_DATA_SCHEME = re.compile(r"(?<![A-Za-z])data:[^\s,]*\Z", re.I)
_DATA_HEADER_CHARS = 256
_ENCODED_TOKEN = re.compile(
    r"(?<![A-Za-z0-9+/_-])[A-Za-z0-9+/_-]{12,}={0,2}(?![A-Za-z0-9+/_-])"
)
# Decoders such as ``base64.b64decode`` ignore inserted '=' and whitespace, so
# a payload split by one to three of them (including MIME CRLF wrapping and
# CRLF plus a folding space) is rejoined and scanned a second time.
_SPLIT = re.compile(r"(?<=[A-Za-z0-9+/_-])[=\s]{1,3}(?=[A-Za-z0-9+/_-])")
_URLSAFE = str.maketrans("-_", "+/")
# Signatures are searched anywhere in the decoded bytes, so a payload hidden
# behind a short prefix is still found. Each has >= 4 fixed bytes except
# JPEG (3 fixed bytes plus a marker or fill byte, about 26 bits). Matches on
# decoded ordinary text are rare but not impossible; random base64 can match.
_MEDIA_SIGNATURE = re.compile(
    rb"\x89PNG\r\n\x1a\n|\xff\xd8\xff[\xc0-\xff]|GIF8[79]a|II\*\x00|MM\x00\*"
    rb"|%PDF-|RIFF.{4}WEBP|BM.{4}\x00\x00\x00\x00|(?i:<svg)(?:\s|/?>)",
    re.S,
)


def _token_has_media(token: str) -> bool:
    """Search the token decoded from each of the four base64 alignments.

    A payload may start 1-3 characters into a token, and a prefix or
    trailing character changes the length, so pad-to-length decoding of the
    whole token would either misalign or raise. Each aligned slice is cut to
    whole 4-character groups of the standard alphabet, so decoding cannot fail.
    """
    core = token.rstrip("=").translate(_URLSAFE)
    for offset in range(4):
        end = offset + (len(core) - offset) // 4 * 4
        if end - offset >= 8 and _MEDIA_SIGNATURE.search(
            binascii.a2b_base64(core[offset:end])
        ):
            return True
    return False


def _scan_tokens(text: str) -> bool:
    return any(_token_has_media(match[0]) for match in _ENCODED_TOKEN.finditer(text))


def _has_base64_data_uri(text: str) -> bool:
    # Anchor on ``;base64,`` and look back at most _DATA_HEADER_CHARS, and
    # never past the previous comma, which ends any earlier URI header. Every
    # mark ends in a comma, so total work stays linear in the text.
    for mark in _BASE64_MARK.finditer(text):
        floor = max(0, mark.start() - _DATA_HEADER_CHARS)
        comma = text.rfind(",", floor, mark.start())
        header = text[comma + 1 if comma >= 0 else floor : mark.start()]
        if _DATA_SCHEME.search(header):
            return True
    return False


def has_encoded_media(text: str) -> bool:
    if _DATA_MEDIA.search(text) or _has_base64_data_uri(text):
        return True
    if _scan_tokens(text):
        return True
    joined = _SPLIT.sub("", text)
    return joined != text and _scan_tokens(joined)
