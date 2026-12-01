"""Source annotation, diagnostic receipt and staged-byte binding for fractions."""

from dataclasses import dataclass

from anydoc2md.output_qa.scientific_fraction import (
    MAX_DEPTH,
    MAX_GLYPHS,
    encloses,
    operand_polynomial,
    parse_fraction,
    valid_box,
)

CONTRACT = "scientific-fraction-reconstruction-2"
REFERENCE = "scientific-fraction-reference-1"


def _fields(row, keys):
    return isinstance(row, dict) and set(row) == set(keys.split())


@dataclass(frozen=True)
class AuthoredFraction:
    tree: dict
    kind: str = "fraction"


def _annotation(row, depth):
    if _fields(row, "kind tokens bbox") and row["kind"] == "glyph_run":
        return valid_box(row["bbox"]) and operand_polynomial(row["tokens"]) is not None
    return (
        depth > 0
        and _fields(row, "kind bar_bbox numerator denominator")
        and row["kind"] == "fraction"
        and valid_box(row["bar_bbox"])
        and _annotation(row["numerator"], depth - 1)
        and _annotation(row["denominator"], depth - 1)
    )


def load_fraction(value) -> AuthoredFraction:
    if (
        not _fields(value, "contract kind tree")
        or value["contract"] != REFERENCE
        or not _annotation(value["tree"], MAX_DEPTH)
        or value["tree"]["kind"] != "fraction"
    ):
        raise ValueError("Invalid fraction structural reference")
    return AuthoredFraction(value["tree"])


def _agrees(node, authored):
    if node["kind"] == "fraction":
        return (
            authored["kind"] == "fraction"
            and all(
                abs(a - b) <= 0.5
                for a, b in zip(node["bar"]["bbox"], authored["bar_bbox"])
            )
            and _agrees(node["numerator"], authored["numerator"])
            and _agrees(node["denominator"], authored["denominator"])
        )
    return (
        authored["kind"] == "glyph_run"
        and tuple(authored["tokens"]) == tuple(node["tokens"])
        and encloses(authored["bbox"], node["bbox"])
    )


def check_fraction(
    witness, blocks, geometry, literal_status
) -> tuple[str, dict | None]:
    if (
        geometry is None
        or geometry["rotation"]
        or any(not block["glyphs"] for block in blocks)
    ):
        return "NOT VERIFIED", None
    glyphs = [glyph for block in blocks for glyph in block["glyphs"]]
    observed = parse_fraction(glyphs, geometry, witness.bbox)
    if observed is None:
        return "NOT VERIFIED", None
    tree = observed.evidence()
    if not _agrees(tree, witness.structure.tree):
        return "FAIL", None
    if literal_status != "PASS":
        return "PASS", None
    if geometry["source_sha256"] != blocks[0]["source_sha256"] or any(
        block["source_sha256"] != geometry["source_sha256"] for block in blocks
    ):
        return "NOT VERIFIED", None
    return "PASS", {
        "contract": CONTRACT,
        "kind": "fraction",
        "status": "PASS",
        "source_sha256": geometry["source_sha256"],
        "page": witness.page,
        "blocks": [
            {"id": block["id"], "output_range": block["output_range"]}
            for block in blocks
        ],
        "glyph_ids": [glyph["id"] for glyph in glyphs],
        "glyph_bounds": [glyph["bbox"] for glyph in glyphs],
        "expression": "$" + observed.latex + "$",
        "tree": tree,
    }


@dataclass
class _Ownership:
    glyph_bounds: list
    vectors: dict
    text: dict
    bars: set


def _indices(value, size):
    return (
        isinstance(value, (tuple, list))
        and len(value) == size
        and all(type(n) is int and n >= 0 for n in value)
    )


def _read_tree(row, depth, owners: _Ownership):
    if _fields(row, "kind tokens glyphs bbox") and row["kind"] == "glyph_run":
        indexes = row["glyphs"]
        poly = operand_polynomial(row["tokens"])
        if (
            not poly
            or not valid_box(row["bbox"])
            or not _indices(indexes, len(poly.literal))
            or len(set(indexes)) != len(indexes)
            or any(i >= len(owners.glyph_bounds) or i in owners.text for i in indexes)
        ):
            raise ValueError("Invalid fraction glyph ownership")
        owned = [owners.glyph_bounds[i] for i in indexes]
        bbox = (
            min(b[0] for b in owned),
            min(b[1] for b in owned),
            max(b[2] for b in owned),
            max(b[3] for b in owned),
        )
        if bbox != tuple(row["bbox"]):
            raise ValueError("Fraction glyph bounds do not match their operand")
        owners.text.update(zip(indexes, poly.literal))
        return poly.expression[1:-1], bbox
    if (
        not depth
        or not _fields(row, "kind bar numerator denominator")
        or row["kind"] != "fraction"
    ):
        raise ValueError("Invalid fraction tree")
    bar = row["bar"]
    if not _fields(bar, "seqno bbox") or not valid_box(bar["bbox"]):
        raise ValueError("Invalid fraction bar")
    seq, box = bar["seqno"], bar["bbox"]
    if (
        type(seq) is not int
        or seq in owners.bars
        or owners.vectors.get(seq) != tuple(box)
    ):
        raise ValueError("Unbound or duplicate fraction bar")
    owners.bars.add(seq)
    top, top_box = _read_tree(row["numerator"], depth - 1, owners)
    bottom, bottom_box = _read_tree(row["denominator"], depth - 1, owners)
    if not top_box[3] < box[1] <= box[3] < bottom_box[1]:
        raise ValueError("Fraction operands do not straddle the bar")
    return r"\frac{" + top + "}{" + bottom + "}", (
        min(box[0], top_box[0], bottom_box[0]),
        top_box[1],
        max(box[2], top_box[2], bottom_box[2]),
        bottom_box[3],
    )


def fraction_source_parts(quality, check):
    """Reject malformed ownership and return literal glyphs for each staged range."""
    item = check["reconstruction"]
    keys = "contract kind status source_sha256 page blocks glyph_ids glyph_bounds expression tree"
    if (
        not _fields(item, keys)
        or item["contract"] != CONTRACT
        or item["kind"] != "fraction"
    ):
        raise ValueError("Invalid fraction reconstruction")
    page, glyphs, blocks = item["page"], item["glyph_ids"], item["blocks"]
    bounds = item["glyph_bounds"]
    if (
        item["source_sha256"] != quality["source_sha256"]
        or type(page) is not int
        or page < 1
        or page != check["page"]
        or not valid_box(check["bbox"])
        or not isinstance(glyphs, list)
        or not 2 <= len(glyphs) <= MAX_GLYPHS
        or not all(_indices(glyph, 4) for glyph in glyphs)
        or not isinstance(bounds, list)
        or len(bounds) != len(glyphs)
        or not all(valid_box(box) and encloses(check["bbox"], box) for box in bounds)
        or not isinstance(blocks, list)
        or not blocks
        or not all(_fields(block, "id output_range") for block in blocks)
        or item["status"] != "PASS"
        or any(
            check.get(key) != "PASS"
            for key in ("status", "mapping", "literal", "structural")
        )
    ):
        raise ValueError("Invalid fraction source binding")
    ordered = sorted(set(map(tuple, glyphs)))
    if ordered != list(map(tuple, glyphs)):
        raise ValueError("Fraction glyph identities are not unique and in source order")
    ranges = [block["output_range"] for block in blocks]
    if (
        [block["id"] for block in blocks]
        != [f"p{page}/b{n}" for n in sorted({g[0] for g in ordered})]
        or ranges != check["output_ranges"]
        or any(not _indices(r, 2) or r[0] >= r[1] for r in ranges)
        or any(a[1] > b[0] for a, b in zip(ranges, ranges[1:]))
    ):
        raise ValueError("Invalid fraction staged ranges")
    vectors = _region_vectors(quality["regions"], page)
    owners = _Ownership(bounds, vectors, {}, set())
    latex, bbox = _read_tree(item["tree"], MAX_DEPTH, owners)
    if (
        not owners.bars
        or len(owners.text) != len(glyphs)
        or item["expression"] != "$" + latex + "$"
        or not encloses(check["bbox"], bbox)
    ):
        raise ValueError("Incomplete fraction tree ownership")
    parts: dict[int, list[str]] = {}
    for i, glyph in enumerate(glyphs):
        parts.setdefault(glyph[0], []).append(owners.text[i])
    return tuple("".join(chars) for chars in parts.values())


def _region_vectors(regions, page):
    prefix = f"p{page}/draw"
    vectors = {}
    for region in regions:
        identity = region["id"]
        if (
            region["page"] != page
            or not isinstance(identity, str)
            or not identity.startswith(prefix)
        ):
            continue
        suffix = identity[len(prefix) :]
        if (
            suffix.isascii()
            and suffix.isdecimal()
            and len(suffix) <= 6
            and region["reasons"]
            in (["stacked_fraction_candidate"], ["horizontal_stroke_candidate"])
        ):
            seq = int(suffix)
            if seq in vectors:
                raise ValueError("Duplicate fraction vector region")
            if valid_box(region["bbox"]):
                vectors[seq] = tuple(region["bbox"])
    return vectors


def verify_authored_fraction(check, witness) -> None:
    if (
        witness is None
        or not isinstance(witness.structure, AuthoredFraction)
        or check["page"] != witness.page
        or tuple(check["bbox"]) != witness.bbox
        or not _agrees(check["reconstruction"]["tree"], witness.structure.tree)
    ):
        raise ValueError(
            "Scientific fraction does not match the pinned source annotation"
        )
