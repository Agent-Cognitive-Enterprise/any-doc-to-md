"""Conservative paint-to-glyph evidence; not a PDF renderer."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import floor

from anydoc2md.format_converters._pdf_paint_prefix import certified_prefix


def overlap(a, b) -> bool:
    return max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])


def contains(a, b) -> bool:
    return a[0] <= b[0] <= b[2] <= a[2] and a[1] <= b[1] <= b[3] <= a[3]


class Spatial:
    """Index small rectangles by page tiles; store large shapes once."""

    def __init__(self, entries):
        self.tiles = defaultdict(list)
        self.large = []
        self.entries = []
        for item, bbox in entries:
            entry = (len(self.entries), item, bbox)
            self.entries.append(entry)
            cells = self._cells(bbox)
            if cells is None:
                self.large.append(entry)
            else:
                for cell in cells:
                    self.tiles[cell].append(entry)

    @staticmethod
    def _cells(bbox):
        if any(abs(value) > 1e8 for value in bbox):
            return None
        x0, y0, x1, y1 = (floor(value / 32) for value in bbox)
        if (x1 - x0 + 1) * (y1 - y0 + 1) > 64:
            return None
        return [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]

    def query(self, bbox):
        cells = self._cells(bbox)
        if cells is None:
            entries = self.entries
        else:
            entries = self.large + [
                entry for cell in cells for entry in self.tiles.get(cell, ())
            ]
        seen = set()
        for index, item, rect in entries:
            if index not in seen and overlap(rect, bbox):
                seen.add(index)
                yield item


def attach_paint(page, blocks, log, clipping: bool, *, certify_prefix=False):
    traces = [
        {
            key: trace[key]
            for key in ("seqno", "type", "opacity", "dir", "bbox", "chars", "color")
        }
        for trace in page.get_texttrace()
    ]
    # A paint operation can be split into multiple font traces. The operation's
    # bounding box is glyph ink only when the whole operation owns one glyph.
    glyphs_per_paint = Counter()
    for trace in traces:
        glyphs_per_paint[trace["seqno"]] += len(trace["chars"])
    owners = defaultdict(list)
    text = []
    for index, trace in enumerate(traces):
        for char in trace["chars"]:
            point = char[2]
            try:
                key = (chr(char[0]), round(point[0], 2), round(point[1], 2))
            except ValueError:
                continue
            seq = trace["seqno"]
            bbox = (
                log[seq][1]
                if glyphs_per_paint[seq] == 1 and 0 <= seq < len(log)
                else char[3]
            )
            item = (index, key, bbox)
            owners[key].append(item)
            text.append((item, bbox))
    competing = Spatial(text)
    overpaint = Spatial(
        ((index, bbox), bbox)
        for index, (kind, bbox) in enumerate(log)
        if kind
        in {"fill-path", "stroke-path", "fill-image", "fill-imgmask", "fill-shade"}
    )
    bounds = _PageBounds(
        (0, 0, page.cropbox.width, page.cropbox.height),
        clipping or page.rotation != 0,
        certified_prefix(page, log, traces) if clipping and certify_prefix else 0,
    )
    for block in blocks:
        for line in block["lines"]:
            for span in line["spans"]:
                for char in span["chars"]:
                    key = (char["c"], *(round(value, 2) for value in char["origin"]))
                    matches = owners.get(key, ())
                    char["paint_seqnos"] = [
                        traces[item[0]]["seqno"] for item in matches
                    ]
                    if len(matches) == 1:
                        trace = traces[matches[0][0]]
                        seq = trace["seqno"]
                        if glyphs_per_paint[seq] == 1 and 0 <= seq < len(log):
                            char["ink_bbox"] = log[seq][1]
                    char["visibility"] = _visibility(
                        matches,
                        traces,
                        competing,
                        overpaint,
                        bounds,
                    )
    return traces, bounds


@dataclass(frozen=True)
class _PageBounds:
    crop: tuple[float, float, float, float]
    uncertain: bool
    prefix: int


def _visibility(matches, traces, text, overpaint, bounds: _PageBounds):
    if len(matches) > 1:
        return "conflicting"
    if not matches:
        return "uncertain"
    index, key, rect = matches[0]
    trace = traces[index]
    if any(
        other != index
        and (
            other_key == key
            or (
                {key[0], other_key[0]} != {"=", "\u0338"}
                and (contains(other_rect, rect) or contains(rect, other_rect))
            )
        )
        for other, other_key, other_rect in text.query(rect)
    ):
        return "conflicting"
    if trace["type"] == 3 or trace["opacity"] == 0:
        return "invisible"
    if (
        (bounds.uncertain and trace["seqno"] >= bounds.prefix)
        or trace["type"] != 0
        or trace["opacity"] != 1
        or not contains(bounds.crop, rect)
        or any(seq > trace["seqno"] for seq, _ in overpaint.query(rect))
    ):
        return "uncertain"
    return "visible"
