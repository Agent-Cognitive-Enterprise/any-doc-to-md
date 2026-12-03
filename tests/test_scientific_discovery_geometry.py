"""Point-space validation precedes discovery receipt quantisation."""

from types import SimpleNamespace

import pytest

from anydoc2md.format_converters._pdf_scientific import _regions
from anydoc2md.output_qa import scientific_discovery as discovery
from anydoc2md.output_qa.scientific_fixed_point import quantise_box

from .test_scientific_discovery_grouping import glyph


@pytest.mark.parametrize(("where", "value"), [
    ("bbox", (4, 0, 2, 5)),
    ("bbox", (0, 0, float("nan"), 5)),
    ("bbox", (0, 0, 10000001, 5)),
    ("origin", (0, float("inf"))),
    ("direction", (1,)),
    ("outline_bbox", (0, 0, 1, True)),
    ("size", 0),
])
def test_malformed_page_never_produces_discovery_rows(where, value):
    g = glyph(0, "A", (1, 1, 2, 4))  # Malformed prose also invalidates the diagnostic.
    g[where] = value
    geometry = {"page": 2, "visual_paint": [], "drawings": []}
    blocks = [{"bbox": (0, 0, 20, 20), "glyphs": [g]}]
    with pytest.raises(ValueError, match="Malformed discovery geometry on page 2: glyph"):
        _regions(geometry, blocks, discover=True)


@pytest.mark.parametrize("fault", ["block bounds", "drawing bounds", "drawing width", "visual paint bounds"])
def test_malformed_non_glyph_geometry_never_produces_discovery_rows(fault):
    box = (0, 0, 20, 20)
    inverted = (20, 0, 0, 20)
    blocks = [{"bbox": inverted if fault == "block bounds" else box, "glyphs": []}]
    draw = {"bbox": inverted if fault == "drawing bounds" else box,
            "bar_paint": True, "type": "s", "width": float("inf") if fault == "drawing width" else 1}
    geometry = {
        "page": 2, "drawings": [draw],
        "visual_paint": [("image", inverted if fault == "visual paint bounds" else box)],
    }
    reason = "drawing" if fault.startswith("drawing") else fault
    with pytest.raises(ValueError, match=f"Malformed discovery geometry on page 2: {reason}"):
        _regions(geometry, blocks, discover=True)

def test_same_centipoint_box_does_not_hide_full_precision_overrun(monkeypatch):
    outer = (10.001, 20, 40, 50)
    inside_cell_but_outside_proposal = (10.0005, 20, 40, 50)
    assert quantise_box(outer) == quantise_box(inside_cell_but_outside_proposal)
    g = glyph(0, "+", inside_cell_but_outside_proposal)
    part = discovery.Piece((SimpleNamespace(glyphs=[g]),), (), outer)
    monkeypatch.setattr(discovery, "quantise_box", lambda _: pytest.fail("quantised before validation"))
    with pytest.raises(ValueError, match="proposal containment"):
        discovery._proposal({"page": 1}, part, 0, [part], [g])
