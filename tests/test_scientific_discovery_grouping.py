"""Small geometry controls for individual proposal decisions."""

from dataclasses import replace
from types import SimpleNamespace

import pytest

from anydoc2md.output_qa import scientific_discovery as discovery

from .test_scientific_radical import _bar


def glyph(i, text, box, baseline=20, **extra):
    return {
        "id": (i, 0, 0, 0), "text": text, "bbox": box, "origin": (box[0], baseline),
        "direction": (1., 0.), "size": 10, "font": "Math", "visibility": "visible",
        "paint_seqnos": [0], "output_range": (i * 4, i * 4 + len(text.encode())),
    } | extra


def proposals(glyphs, drawings=()):
    return discovery.discover_regions(
        {"page": 1, "rotation": 0, "drawings": drawings, "visual_paint": []},
        [{"glyphs": glyphs}], [],
    )


def math_line(text, start, x=10, y=20):
    return [
        glyph(start + i, ch, (x + i * 4, y - 7, x + i * 4 + 4, y + 2), y,
              id=(start, 0, 0, i))
        for i, ch in enumerate(text)
    ]


def test_lone_fences_attach_before_tight_close_open_juxtaposition():
    glyphs = [
        glyph(0, "(", (6, 12, 10, 22)), *math_line("x+1", 1),
        glyph(4, ")", (22, 12, 26, 22)),
        *math_line("(y-2)", 5, x=27),
    ]
    (row,) = proposals(glyphs)
    assert row["bbox"] == (6, 12, 47, 22)
    assert row["proposal"]["glyph_count"] == 10
    assert row["proposal"]["expression"] == "$(x + 1)(y - 2)$"


@pytest.mark.parametrize("right_baseline", [20, 16])
def test_staggered_fence_join_depends_on_its_body_baseline(right_baseline):
    source = [
        *math_line("(x+1)", 0),
        glyph(5, "(", (31, 9, 35, 19), 13),
        *math_line("y-2)", 6, x=35, y=right_baseline),
    ]
    rows = proposals(source)
    if right_baseline == 20:
        assert len(rows) == 1
        assert rows[0]["proposal"]["glyph_count"] == len(source)
    else:
        assert len(rows) == 2


@pytest.mark.parametrize(("opening_y", "bounds", "expected"), [
    (13, (31, 9, 35, 19), True),
    (13, (31, 3, 35, 13), False),  # Touching edges are not vertical overlap.
    (11, (31, 9, 35, 19), False),  # Overlaps, but baseline delta exceeds .85 em.
])
def test_staggered_fence_limits_are_independent_of_body_alignment(opening_y, bounds, expected):
    left = SimpleNamespace(runs=[SimpleNamespace(glyphs=math_line("x+1", 0))])
    right = SimpleNamespace(runs=[SimpleNamespace(glyphs=math_line("y-2", 8, x=35))])
    close = glyph(5, ")", (26, 13, 30, 22))
    opening = glyph(6, "(", bounds, opening_y)
    assert discovery._same_factor_line(close, opening, left, right) is expected


@pytest.mark.parametrize("defect", [None, "duplicate", "uncertain", "raised", "right", "overlap"])
def test_conclusion_marker_must_be_unique_visible_and_leading(defect):
    body = math_line("x=2", 1, x=14)
    marker = glyph(0, "∴", (10, 13, 14, 22))
    if defect == "right":
        marker |= {"origin": (26, 20), "bbox": (26, 13, 30, 22)}
    elif defect == "uncertain":
        marker["visibility"] = "uncertain"
    elif defect == "raised":
        marker["origin"] = (10, 17)
    elif defect == "duplicate":
        body[-1]["text"] = "∴"
    elif defect == "overlap":
        marker["bbox"] = (10, 13, 14.3, 22)
    marker["output_range"] = (0, 3)
    marker["id"] = body[0]["id"][:3] + (-1,)
    (row,) = proposals([marker, *body])
    expected = r"$\therefore x = 2$" if defect is None else None
    assert row["proposal"]["expression"] == expected


@pytest.mark.parametrize("feature", ["breaks", "condition"])
def test_conclusion_refuses_unsupported_chain_features(monkeypatch, feature):
    body = math_line("x=2", 1, x=14)
    marker = glyph(0, "∴", (10, 13, 14, 22))
    geometry = {"drawings": [], "visual_paint": []}
    box = (10, 13, 26, 22)
    assert discovery._conclusion([marker, *body], geometry, box) == r"\therefore x = 2"
    chain = discovery.parse_chain(body, geometry, box)
    assert chain is not None
    # Inject the unsupported shape at the parser boundary so the earlier
    # glyph alignment guard cannot accidentally satisfy this test.
    changed = replace(chain, **{feature: (1,) if feature == "breaks" else chain})
    monkeypatch.setattr(discovery, "parse_chain", lambda *_: changed)
    assert discovery._conclusion([marker, *body], geometry, box) is None


@pytest.mark.parametrize("paint_order", ["root-first", "fraction-first"])
def test_fraction_under_native_radical_groups_independently_of_paint_order(paint_order):
    root_id, fraction_id = (1, 2) if paint_order == "root-first" else (2, 1)
    root = glyph(0, "\u221a", (2, 16, 12, 20), 17,
                 outline_bbox=(2, 16, 12, 20),
                 outline_evidence={"vinculum_seqno": root_id})
    glyphs = [root, glyph(1, "x", (12, 21, 18, 27), 26), glyph(2, "y", (12, 34, 18, 40), 39)]
    drawings = sorted([_bar(root_id, 12, 18, 17), _bar(fraction_id, 12, 18, 31)],
                      key=lambda b: b["seqno"])
    (row,) = proposals(glyphs, drawings)
    assert row["proposal"]["rule_ids"] == ["p1/draw1", "p1/draw2"]
    assert row["proposal"]["expression"] == r"$\sqrt{\frac{x}{y}}$"


def test_deep_rule_dependencies_take_quadratic_work(monkeypatch):
    count = discovery.MAX_PARTS
    bars = [
        SimpleNamespace(seqno=i, bbox=(0, i / 100, 10 + i / 1000, i / 100 + .001))
        for i in range(count)
    ]
    runs = [SimpleNamespace(glyphs=[
        {"size": 10, "outline_evidence": {"vinculum_seqno": i}} for i in range(count)
    ])]
    under = discovery._under_vinculum
    checks = 0

    def counted(*args):
        nonlocal checks
        checks += 1
        return under(*args)

    monkeypatch.setattr(discovery, "_under_vinculum", counted)
    assert list(discovery._inside_first(bars, runs)) == bars[::-1]
    assert count ** 2 <= checks <= 2 * count ** 2


def test_overlapping_proposals_abstain():
    rows = proposals([*math_line("a=b", 0), *math_line("c+d", 3, x=11, y=26)])
    assert len(rows) == 2 and all(
        row["reasons"][-1] == "competing_math_regions"
        and row["proposal"]["parse_status"] == "abstained" for row in rows
    )


def test_interleaved_unowned_glyph_requires_abstention():
    (row,) = proposals([*math_line("a=b", 0), glyph(3, "z", (14, 15, 17, 19))])
    assert row["reasons"][-1] == "interleaved_source_glyphs"
    assert row["proposal"]["parse_status"] == "abstained"


@pytest.mark.parametrize("axis", ["runs", "drawings"])
def test_page_complexity_caps_remain_hard_failures(monkeypatch, axis):
    monkeypatch.setattr(discovery, "MAX_PARTS", 1)
    glyphs, drawings = math_line("x=1", 0), []
    if axis == "runs":
        glyphs += math_line("y=2", 3, x=60)
    else:
        drawings = [_bar(1, 12, 18, 17), _bar(2, 12, 18, 31)]
    with pytest.raises(discovery.ResourceExceeded, match="page complexity"):
        proposals(glyphs, drawings)


def test_full_precision_grouping_and_outward_centipoints_only_at_receipt_boundary():
    # Negative, sub-centipoint coordinates: the row bbox keeps the exact
    # union while receipt boxes floor lower and ceil upper edges.
    boxes = [(-10.0049, -3.001, -6.0001, 5.999), (-6.0, -3.0, -2.0, 6.0), (-2.0, -3.0, 2.0049, 6.0)]
    glyphs = [glyph(i, ch, box, 4.5, id=(0, 0, 0, i)) for i, (ch, box) in enumerate(zip("a=b", boxes))]
    (row,) = proposals(glyphs)
    assert row["bbox"] == (-10.0049, -3.001, 2.0049, 6.0)
    assert row["proposal"]["box_cpt"] == [-1001, -301, 201, 600]
    assert row["proposal"]["glyph_bounds_cpt"] == [
        [-1001, -301, -600, 600], [-600, -300, -200, 600], [-200, -300, 201, 600],
    ]
    assert row["proposal"]["expression"] == "$a = b$"
