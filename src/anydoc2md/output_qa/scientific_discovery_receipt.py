"""Closed receipt claims for unverified, reference-free math proposals."""

import re

from anydoc2md.output_qa.scientific_discovery import MAX_PARTS, MAX_PROPOSAL_GLYPHS
from anydoc2md.output_qa.scientific_fixed_point import encloses_centipoints, quantise_box, valid_centipoint_box
from anydoc2md.output_qa.scientific_fraction import encloses, valid_box

# v6 retains v5's dual box layout and versions the conclusion grammar.
DISCOVERY_QUALITY_CONTRACT = "scientific-quality-6"
_PROPOSAL_KEYS = frozenset({
    "layout", "glyph_count", "glyph_ranges", "box_cpt", "glyph_bounds_cpt", "rule_ids", "parse_status", "expression",
})
_BASE_REASON = "reference_free_math_candidate"
_EXTRA_REASONS = ("competing_math_regions", "interleaved_source_glyphs", "proposal_glyph_limit")
_RULE_REASONS = (["stacked_fraction_candidate"], ["horizontal_stroke_candidate"])
_LATEX = re.compile(r"(?:[A-Za-z0-9+\-=<>()[\]{}^ ]|\\(?:frac|sqrt|quad|ne|le|ge))+\Z")
_STRUCTURAL_TOKEN = re.compile(r"\\[a-z]+|[()\[\]{}=<>]")
_FENCES = dict(zip(")]}", "([{", strict=True))
_RELATIONS = {"=", "<", ">", r"\ne", r"\le", r"\ge"}
_CONCLUSION_PREFIX = r"\therefore "


def _valid_expression(value):
    if not isinstance(value, str) or not 3 <= len(value) <= 1024 or value[0] != "$" or value[-1] != "$":
        return False
    body = value[1:-1]
    if body.startswith(_CONCLUSION_PREFIX):
        body = body[len(_CONCLUSION_PREFIX):]
        if not _top_level_relation(body):
            return False
    return bool(body.strip() and _LATEX.fullmatch(body))


def _top_level_relation(body):
    stack = []
    found = False
    for match in _STRUCTURAL_TOKEN.finditer(body):
        token = match[0]
        if token in ("(", "[", "{"):
            stack.append(token)
        elif token in _FENCES:
            if not stack or stack.pop() != _FENCES[token]:
                return False
        elif token == r"\quad":
            return False
        elif not stack and token in _RELATIONS:
            found |= bool(body[:match.start()].strip() and body[match.end():].strip())
    return found and not stack


def valid_discovery(value):
    if not isinstance(value["options"], dict):
        return False
    enabled = value["options"].get("discover_math") is True
    rows = [row for row in value["regions"] if "proposal" in row]
    if not enabled:
        return not rows
    if value["reference_checks"] or value["reference_sha256"] is not None:
        return False
    pages = {row["page"] for row in value["pages"] if type(row["page"]) is int}
    by_id = {row["id"]: row for row in value["regions"] if isinstance(row["id"], str)}
    capacity = value["options"]["budget"]["page_items"]
    seen_ranges, seen_rules, seen_ids = set(), set(), set()
    counts = {}
    for row in rows:
        if not _valid_proposal(row, capacity) or row["page"] not in pages or row["id"] in seen_ids:
            return False
        part = row["proposal"]
        ranges = {tuple(r) for r in part["glyph_ranges"]}
        rules = set(part["rule_ids"])
        if ranges & seen_ranges or rules & seen_rules or any(
            not _rule_belongs(by_id.get(rule), row) for rule in rules
        ):
            return False
        seen_ranges.update(ranges)
        seen_rules.update(rules)
        seen_ids.add(row["id"])
        page = row["page"]
        counts[page] = counts.get(page, 0) + 1
        if counts[page] > MAX_PARTS:
            return False
    ordered = sorted(seen_ranges)
    return not any(a[1] > b[0] for a, b in zip(ordered, ordered[1:]))


def _rule_belongs(rule, proposal):
    if (
        not rule or rule["reasons"] not in _RULE_REASONS
        or rule["page"] != proposal["page"] or not valid_box(rule["bbox"])
        or not encloses(proposal["bbox"], rule["bbox"])
    ):
        return False
    x0, y0, x1, y1 = rule["bbox"]
    return x1 - x0 >= 3 and y1 - y0 <= min(1.5, (x1 - x0) / 10)


def _matching_box(box_cpt, bbox):
    """The integer box must be exactly the outward quantisation of the row box."""
    try:
        return valid_centipoint_box(box_cpt) and box_cpt == quantise_box(bbox)
    except ValueError:
        return False


def _valid_proposal(row, capacity):
    part = row["proposal"]
    page = row["page"]
    if (
        type(page) is not int or page <= 0 or not isinstance(row["id"], str)
        or not re.fullmatch(rf"p{page}/math[0-9]+", row["id"])
        or row["status"] != "NOT VERIFIED" or not valid_box(row["bbox"])
        or row["reasons"] not in ([_BASE_REASON], *([_BASE_REASON, r] for r in _EXTRA_REASONS))
        or "output_range" in row
        or not isinstance(part, dict)
        or part.keys() != _PROPOSAL_KEYS
        or part["layout"] not in ("inline", "display")
        or not _matching_box(part["box_cpt"], row["bbox"])
    ):
        return False
    ranges, bounds, count = part["glyph_ranges"], part["glyph_bounds_cpt"], part["glyph_count"]
    rules, expression = part["rule_ids"], part["expression"]
    if (
        type(count) is not int or not 1 <= count <= capacity
        or not isinstance(ranges, list) or not isinstance(bounds, list)
        or not all(isinstance(r, list) and len(r) == 2
                   and all(type(n) is int for n in r) and 0 <= r[0] < r[1] <= r[0] + 4 for r in ranges)
        or any(a[1] > b[0] for a, b in zip(ranges, ranges[1:]))
        or not isinstance(rules, list) or len(rules) > MAX_PARTS
        or not all(isinstance(r, str) and re.fullmatch(rf"p{page}/draw[0-9]+", r) for r in rules)
        or len(rules) != len(set(rules))
    ):
        return False
    if count > MAX_PROPOSAL_GLYPHS:
        return (
            not ranges and not bounds and row["reasons"] == [_BASE_REASON, "proposal_glyph_limit"]
            and part["parse_status"] == "abstained" and expression is None
        )
    if (
        "proposal_glyph_limit" in row["reasons"] or len(ranges) != count or len(bounds) != count
        or not all(valid_centipoint_box(b) and encloses_centipoints(part["box_cpt"], b) for b in bounds)
    ):
        return False
    if part["parse_status"] == "abstained":
        return expression is None
    return (
        part["parse_status"] == "parsed_unverified" and len(row["reasons"]) == 1
        and _valid_expression(expression)
    )


def verify_discovery_ranges(quality, source, size):
    for row in quality["regions"]:
        if "proposal" not in row:
            continue
        for start, end in row["proposal"]["glyph_ranges"]:
            if end > size or end - start > 4:
                raise ValueError("Invalid staged math discovery range")
            source.seek(start)
            char = source.read(end - start).decode("utf-8")
            if len(char) != 1 or char.isspace():
                raise ValueError("Invalid staged math discovery glyph")
