"""Render only verified, independently witnessed diagnostic expressions."""

import re

from anydoc2md.output_qa.scientific_polynomial import parse_expression, parse_glyphs
from anydoc2md.output_qa.scientific_structure import Structure

CONTRACT = "scientific-reconstruction-1"
_POWER = re.compile(r"\$([A-Za-z])\^\{([0-9])\}\$")
_INEQUALITY = re.compile(r"\$([A-Za-z0-9]) \\ne ([A-Za-z0-9])\$")


def render_reference(structure: Structure) -> str:
    left, right = structure.operands
    if structure.kind == "raised_power":
        return "$" + left + "^{" + right + "}$"
    return f"${left} \\ne {right}$"


def verifies_rendering(structure: Structure, value: str) -> bool:
    pattern = _POWER if structure.kind == "raised_power" else _INEQUALITY
    match = pattern.fullmatch(value)
    return bool(match and match.groups() == structure.operands)


def expression_operands(kind, value) -> tuple[str, ...] | None:
    if not isinstance(kind, str) or not isinstance(value, str) or len(value) > 16:
        return None
    pattern = {"raised_power": _POWER, "overlaid_inequality": _INEQUALITY}.get(kind)
    match = pattern.fullmatch(value) if pattern is not None else None
    return match.groups() if match else None


def valid_expression(kind, value) -> bool:
    if kind == "polynomial":
        parsed = parse_expression(value)
        return bool(parsed and parsed.owners)
    return expression_operands(kind, value) is not None


def diagnostic_expression(
    witness, check: dict, blocks: list[dict], source_sha256: str
) -> dict | None:
    if witness.structure is None or any(
        check.get(key) != "PASS" for key in ("mapping", "literal", "structural")
    ):
        return None
    (block,) = (row for row in blocks if row["output_range"] in check["output_ranges"])
    if (
        block["source_sha256"] != source_sha256
        or block["source_literal"] != witness.expected
    ):
        return None
    polynomial = witness.structure.kind == "polynomial"
    spatial = parse_glyphs(block["glyphs"]) if polynomial else None
    if polynomial and (spatial is None or spatial.tokens != witness.structure.operands):
        return None
    expression = spatial.expression if spatial is not None else render_reference(witness.structure)
    valid = valid_expression("polynomial", expression) if polynomial else verifies_rendering(witness.structure, expression)
    if not valid:
        raise ValueError("Scientific reconstruction failed independent output grammar")
    return {
        "contract": CONTRACT,
        "source_sha256": source_sha256,
        "page": witness.page,
        "block": block["id"],
        "glyph_ids": [ch["id"] for ch in block["glyphs"]],
        "literal_output_range": block["output_range"],
        "expression": expression,
        "transformation": "independently_witnessed_latex_1",
        "kind": witness.structure.kind,
        "status": "PASS",
    } | ({"power_owners": spatial.owners} if spatial is not None else {})
