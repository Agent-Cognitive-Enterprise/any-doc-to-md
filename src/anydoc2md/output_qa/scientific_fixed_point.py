"""Exact outward fixed-point boxes for compact receipt serialization.

Discovery and parsing use full-precision PDF geometry. Only the receipt
boundary converts boxes to integer centipoints (0.01 pt), flooring the
lower corner and ceiling the upper corner so a quantised box always
contains the original one.
"""

from math import isfinite

CENTIPOINTS_PER_POINT = 100
MAX_ABS_POINTS = 10_000_000  # Matches valid_box's coordinate bound.
MAX_ABS_CENTIPOINTS = MAX_ABS_POINTS * CENTIPOINTS_PER_POINT


def _scaled_ratio(value) -> tuple[int, int]:
    if type(value) not in (int, float) or not isfinite(value) or abs(value) > MAX_ABS_POINTS:
        raise ValueError(f"Cannot quantise receipt coordinate {value!r}")
    numerator, denominator = value.as_integer_ratio()
    return numerator * CENTIPOINTS_PER_POINT, denominator


def floor_centipoints(value) -> int:
    """Exact floor of value * 100; never rounds through binary multiplication."""
    numerator, denominator = _scaled_ratio(value)
    return numerator // denominator


def ceil_centipoints(value) -> int:
    numerator, denominator = _scaled_ratio(value)
    return -(-numerator // denominator)


def quantise_box(box) -> list[int]:
    """Return the smallest enclosing centipoint box for a finite point box."""
    if not isinstance(box, (list, tuple)) or len(box) != 4:
        raise ValueError(f"Cannot quantise receipt box {box!r}")
    x0, y0, x1, y1 = box
    quantised = [floor_centipoints(x0), floor_centipoints(y0), ceil_centipoints(x1), ceil_centipoints(y1)]
    if x0 > x1 or y0 > y1:  # All four are finite numbers once quantised.
        raise ValueError(f"Cannot quantise inverted receipt box {box!r}")
    return quantised


def valid_centipoint_box(value) -> bool:
    return (
        isinstance(value, list) and len(value) == 4
        and all(type(n) is int and abs(n) <= MAX_ABS_CENTIPOINTS for n in value)
        and value[0] <= value[2] and value[1] <= value[3]
    )


def encloses_centipoints(outer, inner) -> bool:
    return outer[0] <= inner[0] and outer[1] <= inner[1] and inner[2] <= outer[2] and inner[3] <= outer[3]
