"""Prove a clean, bounded paint prefix before unknown clipping or Forms."""

import re

import fitz

# Treat every text rendering-mode operator as a barrier, and recognize
# PDF delimiters as token boundaries as well as whitespace. False barriers
# inside literals can only withhold a witness.
_LEFT = rb"(?<![^\s<>()\[\]{}/%])"
_RIGHT = rb"(?=$|[\s<>()\[\]{}/%])"
_BARRIER = re.compile(_LEFT + rb"(?:Do|W\*?|Tr|BI)" + _RIGHT)
_END_TEXT = re.compile(_LEFT + rb"ET" + _RIGHT)
_LIMIT = 256 * 1024


def certified_prefix(page, log, traces) -> int:
    """Return the exclusive paint sequence limit, or zero if replay is inconclusive."""
    contents = page.read_contents()
    if len(contents) > _LIMIT or page.rotation:
        return 0
    barrier = _BARRIER.search(contents)
    if not barrier:
        return 0
    end = max((match.end() for match in _END_TEXT.finditer(contents, 0, barrier.start())), default=0)
    if not end:
        return 0
    # Native replay of the unmodified prefix establishes which exact paint
    # operations precede unresolved effects, not that later paints are safe.
    try:
        with fitz.open() as copy:
            copy.insert_pdf(
                page.parent, from_page=page.number, to_page=page.number, links=False, annots=False, widgets=False,
            )
            target = copy[0]
            xref = copy.get_new_xref()
            copy.update_object(xref, "<<>>")
            copy.update_stream(xref, contents[:end] + b"\n")
            target.set_contents(xref)
            prefix_log = target.get_bboxlog()
            count = len(prefix_log)
            if not count or prefix_log != log[:count] or any(
                path["type"] == "clip" for path in target.get_drawings(extended=True)
            ):
                return 0
            keys = ("seqno", "type", "opacity", "dir", "bbox", "chars")
            replay = [tuple(row[key] for key in keys) for row in target.get_texttrace()]
            expected = [tuple(row[key] for key in keys) for row in traces if row["seqno"] < count]
            return count if replay == expected else 0
    except (RuntimeError, ValueError):
        return 0
