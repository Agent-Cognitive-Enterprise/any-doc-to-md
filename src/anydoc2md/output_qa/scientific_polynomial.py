"""Bounded spatial composition for diagnostic polynomial witnesses."""

import re
from collections import Counter
from dataclasses import dataclass

_TOKEN = re.compile(r"[A-Za-z]\^\{[0-9]\}|[A-Za-z0-9=()+-]")
_VARIABLE = re.compile(r"[A-Za-z](?:\^\{[0-9]\})?")
_LIMIT = 80


@dataclass(frozen=True)
class Polynomial:
    tokens: tuple[str, ...]

    @property
    def expression(self) -> str:
        text = "".join(
            " = " if t == "="
            else f" {t} " if t in {"+", "-"} and i and self.tokens[i - 1] not in {"(", "="}
            else t
            for i, t in enumerate(self.tokens)
        )
        return f"${text.strip()}$"

    @property
    def literal(self) -> str:
        return "".join(self.tokens).translate(str.maketrans("", "", "^{}"))

    @property
    def owners(self) -> tuple[tuple[int, int], ...]:
        offset = 0
        owners = []
        for token in self.tokens:
            if len(token) > 1:
                owners.append((offset, offset + 1))
                offset += 1
            offset += 1
        return tuple(owners)


def compose(tokens: tuple[str, ...]) -> Polynomial | None:
    """Compose integer coefficients, variable factors, powers and paired groups."""
    if not 1 <= len(tokens) <= _LIMIT or any(not _TOKEN.fullmatch(t) for t in tokens):
        return None

    def sum_at(i, depth):
        if i < len(tokens) and tokens[i] in {"+", "-"}:
            i += 1
        i = term_at(i, depth)
        while i < len(tokens) and tokens[i] in {"+", "-"}:
            i = term_at(i + 1, depth)
        return i

    def term_at(i, depth):
        start = i
        while i < len(tokens) and tokens[i].isdigit():
            i += 1
        while i < len(tokens):
            if _VARIABLE.fullmatch(tokens[i]):
                i += 1
            elif tokens[i] == "(" and depth < 4:
                i = sum_at(i + 1, depth + 1)
                if i == len(tokens) or tokens[i] != ")":
                    raise ValueError
                i += 1
            else:
                break
        if i == start:
            raise ValueError
        return i

    try:
        end = sum_at(int(tokens[0] == "="), 0)
    except ValueError:
        return None
    result = Polynomial(tokens)
    return result if end == len(tokens) and len(result.literal) <= _LIMIT else None


def parse_expression(value: str) -> Polynomial | None:
    if not isinstance(value, str) or len(value) > 256 or not value.startswith("$") or not value.endswith("$"):
        return None
    tokens = tuple(_TOKEN.findall(value[1:-1]))
    result = compose(tokens)
    return result if result and result.expression == value else None


def parse_glyphs(glyphs) -> Polynomial | None:
    """Require every visible glyph to have one spatial role; do not use the witness here."""
    if not 1 <= len(glyphs) <= _LIMIT or any(
        g["visibility"] != "visible" or g["direction"] != (1.0, 0.0) for g in glyphs
    ):
        return None
    if len({tuple(g["id"]) for g in glyphs}) != len(glyphs):
        return None
    ordinary = [g for g in glyphs if g["text"] not in {"(", ")"}]
    if not ordinary:
        return None
    (baseline, em), _ = Counter(
        (round(g["origin"][1], 1), round(g["size"], 1)) for g in ordinary
    ).most_common(1)[0]
    if em <= 0:
        return None
    tokens = []
    fences = []
    previous = None
    previous_base = False
    for g in glyphs:
        x, y = g["origin"]
        c = g["text"].replace("\u2212", "-")
        if previous is not None and (
            x <= previous["origin"][0] or x - previous["bbox"][2] > 0.9 * em
        ):
            return None
        rise = baseline - y
        normal_size = 0.9 <= g["size"] / em <= 1.1
        is_base = normal_size and abs(rise) <= 0.17 * em and bool(re.fullmatch("[A-Za-z]", c))
        if c in {"(", ")"} and normal_size and -0.17 * em <= rise <= 0.9 * em:
            if c == "(":
                fences.append(y)
            elif not fences or abs(fences.pop() - y) > 0.18 * em:
                return None
            tokens.append(c)
        elif normal_size and abs(rise) <= 0.17 * em and re.fullmatch("[A-Za-z0-9=+-]", c):
            tokens.append(c)
        elif (previous_base and re.fullmatch("[0-9]", c) and 0.45 <= g["size"] / em <= 0.85
              and 0.20 * em <= rise <= 0.8 * em
              and -0.10 * em <= x - previous["bbox"][2] <= 0.28 * em):
            tokens[-1] += "^{" + c + "}"
        else:
            return None
        previous, previous_base = g, is_base
    return compose(tuple(tokens)) if not fences else None
