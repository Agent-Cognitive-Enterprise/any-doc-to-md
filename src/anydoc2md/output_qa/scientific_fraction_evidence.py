"""Source annotation, diagnostic receipt and staged-byte binding for spatial trees."""

from dataclasses import dataclass

from anydoc2md.output_qa.scientific_fraction import (
    MAX_DEPTH,
    MAX_GLYPHS,
    encloses,
    operand_polynomial,
    parse_fraction,
    parse_spatial,
    valid_box,
)
from anydoc2md.output_qa.scientific_radical import (
    ROOT,
    Radical,
    covers_child,
    index_position,
    render_root,
    sign_contact,
    union,
)
from anydoc2md.output_qa.scientific_outline_receipt import valid_outline_claim

CONTRACT = "scientific-fraction-reconstruction-2"
REFERENCE = "scientific-fraction-reference-1"
RADICAL_CONTRACT = "scientific-radical-reconstruction-1"
RADICAL_REFERENCE = "scientific-radical-reference-1"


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
        or kind not in ("fraction", "radical")
        or value["contract"] != (REFERENCE if kind == "fraction" else RADICAL_REFERENCE)
        or not _annotation(value["tree"], MAX_DEPTH)
        or value["tree"]["kind"] != kind
    ):
        raise ValueError("Invalid spatial structural reference")
    return AuthoredSpatial(value["tree"], kind)


def _agrees(node, authored, bounds):
    if node["kind"] != authored["kind"]:
        return False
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
    radical = witness.structure.kind == "radical"
    observed = (
        parse_spatial(glyphs, geometry, witness.bbox)
        if radical
        else parse_fraction(glyphs, geometry, witness.bbox)
    )
    if radical and not isinstance(observed, Radical):
        return "NOT VERIFIED", None
    if observed is None:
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
        "contract": RADICAL_CONTRACT if radical else CONTRACT,
        "kind": witness.structure.kind,
        "status": "PASS",
        "source_sha256": geometry["source_sha256"],
        "page": witness.page,
        **(
            {"glyph_ranges": [glyph["output_range"] for glyph in glyphs]}
            if radical
            else {
                "blocks": [
                    {"id": block["id"], "output_range": block["output_range"]}
                    for block in blocks
                ],
            }
        ),
        "glyph_ids": [glyph["id"] for glyph in glyphs],
        "glyph_bounds": bounds,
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
    fraction = (
        _fields(row, "kind bar numerator denominator") and row["kind"] == "fraction"
    )
    radical = (
        (_fields(row, "kind bar sign index degree radicand") or
         _fields(row, "kind bar sign index degree radicand outline")) and row["kind"] == "radical"
    )
    if not depth or not (fraction or radical):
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
    if radical:
        sign, index, degree = row["sign"], row["index"], row["degree"]
        if (index is None) != (degree is None) or (
            degree is not None and degree not in tuple("23456789")
        ):
            raise ValueError("Invalid radical index")
        sign_box = _own_glyph(owners, sign, ROOT)
        if "outline" in row and not valid_outline_claim(row["outline"], seq, box, sign_box):
            raise ValueError("Invalid radical contour evidence")
        index_box = _own_glyph(owners, index, degree) if index is not None else sign_box
        child, child_box = _read_tree(row["radicand"], depth - 1, owners)
        if (
            not sign_contact(sign_box, box)
            or not covers_child(sign_box, box, child_box)
            or (index is not None and not index_position(sign_box, box, index_box))
        ):
            raise ValueError("Invalid radical geometry ownership")
        return render_root(degree, child), union(sign_box, index_box, child_box, box)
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


def _own_glyph(owners, index, char):
    if (
        type(index) is not int
        or not 0 <= index < len(owners.glyph_bounds)
        or index in owners.text
    ):
        raise ValueError("Invalid radical glyph ownership")
    owners.text[index] = char
    return owners.glyph_bounds[index]


def fraction_source_parts(quality, check):
    """Reject malformed ownership and return literal glyphs for each staged range."""
    item = check["reconstruction"]
    radical = isinstance(item, dict) and item.get("kind") == "radical"
    keys = (
        "contract kind status source_sha256 page glyph_ids glyph_bounds expression tree"
    )
    keys += " glyph_ranges" if radical else " blocks"
    if not _fields(item, keys) or (item["contract"], item["kind"]) not in (
        (CONTRACT, "fraction"),
        (RADICAL_CONTRACT, "radical"),
    ):
        raise ValueError("Invalid fraction reconstruction")
    page, glyphs, blocks = item["page"], item["glyph_ids"], item.get("blocks")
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
        or (
            not radical
            and (
                not isinstance(blocks, list)
                or not blocks
                or not all(_fields(block, "id output_range") for block in blocks)
            )
        )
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
    ranges = (
        item["glyph_ranges"] if radical else [block["output_range"] for block in blocks]
    )
    if (
        not isinstance(ranges, list)
        or (radical and len(ranges) != len(glyphs))
        or (
            not radical
            and [b["id"] for b in blocks]
            != [f"p{page}/b{n}" for n in sorted({g[0] for g in ordered})]
        )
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
    if not isinstance(item["tree"], dict) or item["tree"]["kind"] != item["kind"]:
        raise ValueError("Spatial tree root does not match its witness kind")
    if radical:
        return tuple(owners.text[i] for i in range(len(glyphs)))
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
