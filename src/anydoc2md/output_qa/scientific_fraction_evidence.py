"""Source annotation, diagnostic receipt and staged-byte binding for spatial trees."""

from dataclasses import dataclass

from anydoc2md.output_qa import scientific_chain_evidence as chain
from anydoc2md.output_qa.scientific_chain import parse_chain

from anydoc2md.output_qa.scientific_fraction import (
    MAX_DEPTH,
    encloses,
    operand_polynomial,
    parse_fraction,
    parse_spatial,
    valid_box,
)
from anydoc2md.output_qa.scientific_radical import ROOT, Radical

CONTRACT = "scientific-fraction-reconstruction-2"
REFERENCE = "scientific-fraction-reference-1"
RADICAL_CONTRACT = "scientific-radical-reconstruction-1"
RADICAL_REFERENCE = "scientific-radical-reference-1"
SPATIAL_REFERENCES = {"fraction": REFERENCE, "radical": RADICAL_REFERENCE, "chain": chain.REFERENCE}
SPATIAL_RECEIPTS = {"fraction": CONTRACT, "radical": RADICAL_CONTRACT, "chain": chain.CONTRACT}
GLYPH_RANGED = {"radical", "chain"}


def _fields(row, keys):
    return isinstance(row, dict) and set(row) == set(keys.split())


@dataclass(frozen=True)
class AuthoredSpatial:
    tree: dict
    kind: str = "fraction"


def _annotation(row, depth):
    if _fields(row, "kind tokens bbox") and row["kind"] == "glyph_run":
        return valid_box(row["bbox"]) and operand_polynomial(row["tokens"]) is not None
    if (
        depth > 0
        and _fields(row, "kind bar_bbox sign_bbox index_bbox degree radicand")
        and row["kind"] == "radical"
    ):
        return (
            valid_box(row["bar_bbox"])
            and valid_box(row["sign_bbox"])
            and (row["degree"] is None or row["degree"] in tuple("23456789"))
            and (
                row["index_bbox"] is None
                if row["degree"] is None
                else valid_box(row["index_bbox"])
            )
            and _annotation(row["radicand"], depth - 1)
        )
    return (
        depth > 0
        and _fields(row, "kind bar_bbox numerator denominator")
        and row["kind"] == "fraction"
        and valid_box(row["bar_bbox"])
        and _annotation(row["numerator"], depth - 1)
        and _annotation(row["denominator"], depth - 1)
    )


def load_spatial(value) -> AuthoredSpatial:
    kind = value.get("kind")
    if (
        not _fields(value, "contract kind tree")
        or not isinstance(kind, str) or kind not in SPATIAL_REFERENCES
        or value["contract"] != SPATIAL_REFERENCES[kind]
        or not (chain.annotated_chain(value["tree"], MAX_DEPTH, _annotation) if kind == "chain"
                else _annotation(value["tree"], MAX_DEPTH))
        or value["tree"]["kind"] != kind
    ):
        raise ValueError("Invalid spatial structural reference")
    return AuthoredSpatial(value["tree"], kind)


def _agrees(node, authored, bounds):
    if node["kind"] != authored["kind"]:
        return False
    if node["kind"] == "chain":
        return chain.agrees_chain(node, authored, lambda a, b: _agrees(a, b, bounds))
    if node["kind"] in {"fraction", "radical"}:
        if any(
            abs(a - b) > 0.5 for a, b in zip(node["bar"]["bbox"], authored["bar_bbox"])
        ):
            return False
    if node["kind"] == "radical":
        return (
            node["degree"] == authored["degree"]
            and encloses(authored["sign_bbox"], bounds[node["sign"]])
            and (
                node["index"] is None
                or encloses(authored["index_bbox"], bounds[node["index"]])
            )
            and _agrees(node["radicand"], authored["radicand"], bounds)
        )
    if node["kind"] == "fraction":
        return _agrees(node["numerator"], authored["numerator"], bounds) and _agrees(
            node["denominator"], authored["denominator"], bounds
        )
    return (
        authored["kind"] == "glyph_run"
        and tuple(authored["tokens"]) == tuple(node["tokens"])
        and encloses(authored["bbox"], node["bbox"])
    )


def check_spatial(witness, blocks, geometry, literal_status) -> tuple[str, dict | None]:
    if (
        geometry is None
        or geometry["rotation"]
        or any(not block["glyphs"] for block in blocks)
    ):
        return "NOT VERIFIED", None
    glyphs = [glyph for block in blocks for glyph in block["glyphs"]]
    kind = witness.structure.kind
    parser = {"chain": parse_chain, "radical": parse_spatial, "fraction": parse_fraction}[kind]
    observed = parser(glyphs, geometry, witness.bbox)
    if observed is None or (kind == "radical" and not isinstance(observed, Radical)):
        return "NOT VERIFIED", None
    tree = observed.evidence()
    bounds = [
        glyph["outline_bbox"] if glyph["text"] == ROOT else glyph["bbox"]
        for glyph in glyphs
    ]
    if not _agrees(tree, witness.structure.tree, bounds):
        return "FAIL", None
    if literal_status != "PASS":
        return "PASS", None
    if geometry["source_sha256"] != blocks[0]["source_sha256"] or any(
        block["source_sha256"] != geometry["source_sha256"] for block in blocks
    ):
        return "NOT VERIFIED", None
    return "PASS", {
        "contract": SPATIAL_RECEIPTS[kind],
        "kind": kind,
        "status": "PASS",
        "source_sha256": geometry["source_sha256"],
        "page": witness.page,
        **(
            {"glyph_ranges": [glyph["output_range"] for glyph in glyphs]}
            if kind in GLYPH_RANGED
            else {
                "blocks": [
                    {"id": block["id"], "output_range": block["output_range"]}
                    for block in blocks
                ],
            }
        ),
        "glyph_ids": [glyph["id"] for glyph in glyphs],
        "glyph_bounds": bounds,
        **({"glyph_layout": [(*glyph["origin"], glyph["size"]) for glyph in glyphs]}
           if kind == "chain" else {}),
        "expression": "$" + observed.latex + "$",
        "tree": tree,
    }


def verify_authored_spatial(check, witness) -> None:
    if (
        witness is None
        or not isinstance(witness.structure, AuthoredSpatial)
        or check["page"] != witness.page
        or tuple(check["bbox"]) != witness.bbox
        or not _agrees(
            check["reconstruction"]["tree"],
            witness.structure.tree,
            check["reconstruction"]["glyph_bounds"],
        )
    ):
        raise ValueError(
            f"Scientific {check['reconstruction']['kind']} does not match the pinned source annotation"
        )
