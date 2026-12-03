"""Exact outward centipoint quantisation at the discovery receipt boundary."""

import math
import random
from fractions import Fraction

import pytest

from anydoc2md.output_qa.scientific_fixed_point import (
    MAX_ABS_CENTIPOINTS,
    ceil_centipoints,
    encloses_centipoints,
    floor_centipoints,
    quantise_box,
    valid_centipoint_box,
)


@pytest.mark.parametrize(("value", "floor", "ceil"), [
    # Binary 0.03 is just below 3/100: naive floor(0.03 * 100) == 3 would
    # move a lower edge inward; the exact floor is 2.
    (0.03, 2, 3),
    # Binary 0.01 is just above 1/100: naive ceil(0.01 * 100) == 1 would
    # move an upper edge inward; the exact ceil is 2.
    (0.01, 1, 2),
    (-0.01, -2, -1),
    (-1.005, -101, -100),
    (12.5, 1250, 1250),
    (3, 300, 300),
    (-7.0, -700, -700),
    (0.0, 0, 0),
])
def test_floor_and_ceil_are_exact_not_binary_multiplication(value, floor, ceil):
    assert floor_centipoints(value) == floor == math.floor(Fraction(value) * 100)
    assert ceil_centipoints(value) == ceil == math.ceil(Fraction(value) * 100)


def test_quantised_boxes_are_outward_and_tight_for_random_negative_and_positive_geometry():
    rng = random.Random(20261203)
    for _ in range(5000):
        x0, x1 = sorted(rng.uniform(-900, 900) for _ in range(2))
        y0, y1 = sorted(rng.uniform(-900, 900) for _ in range(2))
        box = quantise_box((x0, y0, x1, y1))
        exact = [Fraction(v) * 100 for v in (x0, y0, x1, y1)]
        assert box[0] <= exact[0] < box[0] + 1 and box[1] <= exact[1] < box[1] + 1
        assert box[2] - 1 < exact[2] <= box[2] and box[3] - 1 < exact[3] <= box[3]
        assert valid_centipoint_box(box)


def test_monotone_quantisation_preserves_containment_at_shared_edges():
    outer = (-10.004, 2.0, 30.0, 40.006)
    inner = (-10.004, 2.0, 30.0, 40.006)  # Shares every edge with outer.
    nested = (-10.0, 2.01, 29.999, 40.0)
    assert quantise_box(outer) == [-1001, 200, 3000, 4001]
    assert encloses_centipoints(quantise_box(outer), quantise_box(inner))
    assert encloses_centipoints(quantise_box(outer), quantise_box(nested))
    assert not encloses_centipoints(quantise_box(nested), quantise_box(outer))


@pytest.mark.parametrize("edge", range(4))
def test_containment_rejects_one_centipoint_overrun_on_each_edge(edge):
    outer = [-100, -50, 200, 300]
    inner = list(outer)
    assert encloses_centipoints(outer, inner)
    inner[edge] += 1 if edge >= 2 else -1
    assert not encloses_centipoints(outer, inner)


@pytest.mark.parametrize("box", [
    (math.nan, 0, 1, 1), (0, math.inf, 1, 1), (0, 0, 1e7 + 1, 1),
    (True, 0, 1, 1), ("0", 0, 1, 1), (None, 0, 1, 1),
    (0, 0, 1), [0, 0, 1, 1, 1], "0011", (2, 0, 1, 1), (0, 2, 1, 1),
])
def test_malformed_geometry_cannot_be_quantised(box):
    with pytest.raises(ValueError, match="quantise"):
        quantise_box(box)


@pytest.mark.parametrize("box", [
    [0, 0, 1.0, 1], [0, 0, 1, True], [0, 0, 1], (0, 0, 1, 1), [2, 0, 1, 1], [0, 2, 1, 1],
    [0, 0, MAX_ABS_CENTIPOINTS + 1, 1], "0011", None,
])
def test_malformed_centipoint_boxes_are_invalid(box):
    assert not valid_centipoint_box(box)


def test_zero_width_and_extreme_centipoint_boxes_are_valid():
    assert valid_centipoint_box([5, 0, 5, 9])
    assert valid_centipoint_box([-MAX_ABS_CENTIPOINTS, 0, MAX_ABS_CENTIPOINTS, 0])
    assert quantise_box((-1e7, 0, 1e7, 0)) == [-MAX_ABS_CENTIPOINTS, 0, MAX_ABS_CENTIPOINTS, 0]
