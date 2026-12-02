"""Independently annotated relationships supported by the scientific fixture QA."""

import re
from dataclasses import dataclass

from anydoc2md.output_qa.scientific_fraction_evidence import SPATIAL_REFERENCES, AuthoredSpatial, load_spatial
from anydoc2md.output_qa.scientific_polynomial import compose, parse_glyphs

CONTRACT = "scientific-structure-reference-1"


@dataclass(frozen=True)
class Structure:
    kind: str
    glyphs: tuple[str, ...]
    operands: tuple[str, ...]


def load_structure(value) -> Structure | AuthoredSpatial:
    if isinstance(value, dict) and value.get("kind") in tuple(SPATIAL_REFERENCES):
        return load_spatial(value)
    if not isinstance(value, dict) or set(value) != {
        "contract",
        "kind",
        "glyphs",
        "operands",
    }:
        raise ValueError("Invalid scientific structural reference fields")
    kind, glyphs, operands = value["kind"], value["glyphs"], value["operands"]
    if (
        value["contract"] != CONTRACT
        or not isinstance(glyphs, list)
        or not isinstance(operands, list)
    ):
        raise ValueError("Unsupported scientific structural reference")
    if (
        kind == "raised_power"
        and len(glyphs) == 2
        and all(isinstance(item, str) for item in glyphs)
        and re.fullmatch("[A-Za-z]", glyphs[0])
        and re.fullmatch("[0-9]", glyphs[1])
        and operands == glyphs
    ) or (
        kind == "overlaid_inequality"
        and glyphs == ["=", "\u0338"]
        and len(operands) == 2
        and all(
            isinstance(item, str) and re.fullmatch("[A-Za-z0-9]", item)
            for item in operands
        )
    ):
        return Structure(kind, tuple(glyphs), tuple(operands))
    if kind == "polynomial" and all(
        isinstance(item, str) for item in (*glyphs, *operands)
    ):
        result = compose(tuple(operands))
        if result and result.owners and tuple(result.literal) == tuple(
            g.replace("\u2212", "-") for g in glyphs
        ):
            return Structure(kind, tuple(glyphs), tuple(operands))
    raise ValueError(
        "Unsupported operands or glyphs in scientific structural reference"
    )


def check_structure(expected: Structure, blocks: list[dict]) -> str:
    if expected.kind == "polynomial":
        if len(blocks) != 1:
            return "NOT VERIFIED"
        glyphs = blocks[0].get("glyphs", ())
        observed = parse_glyphs(glyphs)
        if not observed:
            return "NOT VERIFIED"
        return "PASS" if (
            tuple(g["text"] for g in glyphs) == expected.glyphs
            and observed.tokens == expected.operands
        ) else "FAIL"
    if len(blocks) != 1 or blocks[0].get("line_count") != 1:
        return "NOT VERIFIED"
    glyphs = blocks[0].get("glyphs", ())
    if not glyphs or any(
        glyph["visibility"] != "visible" or glyph["direction"] != (1.0, 0.0)
        for glyph in glyphs
    ):
        return "NOT VERIFIED"
    letters = tuple(glyph["text"] for glyph in glyphs)
    if expected.kind == "raised_power":
        if letters != expected.glyphs:
            return "FAIL"
        base, power = glyphs
        size = base["size"]
        rise = base["origin"][1] - power["origin"][1]
        gap = power["origin"][0] - base["bbox"][2]
        if not (
            0.45 <= power["size"] / size <= 0.85 and 0.15 * size <= rise <= 0.8 * size
        ):
            return "FAIL"
        return "PASS" if -0.10 * size <= gap <= 0.28 * size else "NOT VERIFIED"
    if letters != (expected.operands[0], *expected.glyphs, expected.operands[1]):
        return "FAIL"
    left, equals, slash, right = glyphs
    x0, y0, x1, y1 = equals["bbox"]
    a, b, c, d = slash["bbox"]
    horizontal = min(x1, c) - max(x0, a)
    vertical = min(y1, d) - max(y0, b)
    if horizontal <= 0 or vertical <= 0:
        return "FAIL"
    size = equals["size"]
    if (
        abs((x0 + x1) - (a + c)) > size * 0.6
        or abs(slash["origin"][1] - equals["origin"][1]) > size * 0.25
        or not left["origin"][0] < equals["origin"][0] < right["origin"][0]
        or any(
            abs(item["origin"][1] - equals["origin"][1]) > size * 0.2
            for item in (left, right)
        )
    ):
        return "NOT VERIFIED"
    return "PASS"
