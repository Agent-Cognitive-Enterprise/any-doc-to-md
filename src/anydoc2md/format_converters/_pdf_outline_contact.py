"""Conservative contour evidence in PDF page coordinates (no rasterizer)."""

from math import isfinite

from anydoc2md.format_converters._pdf_visibility import overlap


def _coordinate_box(points):
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs), max(ys)


def contour_segments(commands):
    """Yield line/cubic control polygons; refuse open or malformed paths."""
    start = point = None
    segments = []
    for key, *coords in commands:
        if not all(isfinite(n) and abs(n) < 1e6 for n in coords):
            return ()
        if key == "m" and point is None:
            start = point = tuple(coords)
        elif key == "l" and point is not None:
            end = tuple(coords)
            segments.append((point, end))
            point = end
        elif key == "c" and point is not None:
            controls = tuple(zip(coords[::2], coords[1::2]))
            segments.append((point, *controls))
            point = controls[-1]
        elif key == "z" and point is not None:
            segments.append((point, start))
            start = point = None
        else:
            return ()
    return tuple(segments) if point is None else ()


def bounds(segments):
    return _coordinate_box([point for segment in segments for point in segment])


def may_overlap(segments, box):
    # Each Bezier is contained in the convex hull of its control points.
    # The filled sign is conservatively covered by its whole rectangle for
    # non-text paint. This helper only clears text lying outside the sign's
    # contour and not wholly within it.
    x0, y0, x1, y1 = box
    if not overlap(bounds(segments), box):
        return False
    if any(
        max(a, x0) <= min(c, x1) and max(b, y0) <= min(d, y1)
        for a, b, c, d in map(_coordinate_box, segments)
    ):
        return True
    return _nonzero_winding((x0, y0), segments)


def _nonzero_winding(point, segments):
    # A disconnected box not crossing any control hull is inside the same
    # winding region for the actual curves and their endpoint chords.
    x, y = point
    winding = 0
    for segment in segments:
        (a, b), (c, d) = segment[0], segment[-1]
        if (b <= y < d or d <= y < b) and a + (y - b) * (c - a) / (d - b) > x:
            winding += 1 if b < d else -1
    return winding != 0


def _at(segment, t):
    while len(segment) > 1:
        segment = tuple(
            (a + (c - a) * t, b + (d - b) * t)
            for (a, b), (c, d) in zip(segment, segment[1:])
        )
    return segment[0]


def stroke_contact(segments, drawing):
    """Require an evaluated contour point strictly inside the rule near its start."""
    if not drawing["bar_paint"] or drawing["type"] != "s" or len(drawing["items"]) != 1:
        return None
    item = drawing["items"][0]
    if item[0] != "l" or item[1][1] != item[2][1]:
        return None
    left, y, right, _ = drawing["bbox"]
    width = drawing["width"]
    if not 0.08 <= width <= 1.5 or right - left < 3:
        return None
    # Stay strictly inside the centerline span so cap style cannot create
    # a positive. A real sampled point proves contact; missed samples refuse.
    inset = min(width / 8, 0.025)
    near = (
        left + inset,
        y - width / 2 + inset,
        min(right - inset, left + width * 1.5),
        y + width / 2 - inset,
    )
    for segment in segments:
        hull = _coordinate_box(segment)
        if max(near[0], hull[0]) > min(near[2], hull[2]) or max(near[1], hull[1]) > min(
            near[3], hull[3]
        ):
            continue
        for i in range(33):
            x, yy = _at(segment, i / 32)
            if near[0] < x < near[2] and near[1] < yy < near[3]:
                return round(x, 6), round(yy, 6)
    return None
