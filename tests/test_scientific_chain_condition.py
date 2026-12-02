"""Generated PDF qualification of wrapped relations and detached conditions."""

import copy
import json

import fitz
import pytest

from anydoc2md.format_converters._pdf_scientific_geometry import file_sha256
from anydoc2md.output_qa.scientific_spatial_receipt import fraction_source_parts
from anydoc2md.output_qa.strict_sidecars import validate_sidecar

from .test_scientific_chain import _fixture
from .test_scientific_fraction import _glyph, _run

SLASH = "\u0338"
EXPRESSION = r"$\frac{a}{b} = \frac{c}{d} = e\quad (x \ne -3)$"
ATTACKS = {
    "missing-fences": "Missing qualifier fences",
    "reused-fence": "Invalid or reused qualifier fence glyph",
    "reused-relation": "Invalid or reused relation glyph",
    "anchor": "Detached composite relation glyphs",
    "detached-overlay": "Detached composite relation glyphs",
    "align": "Ambiguous continuation",
    "baseline": "Ambiguous qualifier: fences and body are not one baseline",
    "qualifier-row": "Ambiguous qualifier: off the final relation baseline",
    "gap": "Ambiguous qualifier: not detached from the chain",
}


def _overlay_font():
    # MuPDF ships a fallback face with the overlay and ASCII in one font.
    # Resolve it through the generated PDF rather than relying on system fonts.
    with fitz.open() as doc:
        page = doc.new_page()
        writer = fitz.TextWriter(page.rect)
        writer.append((50, 80), SLASH, font=fitz.Font("cjk"), fontsize=10)
        writer.write_text(page)
        for xref, *_ in page.get_fonts():
            data = doc.extract_font(xref)[3]
            if data:
                font = fitz.Font(fontbuffer=data)
                if all(font.has_glyph(ord(c), fallback=False) for c in "x=" + SLASH):
                    return font
    raise AssertionError("MuPDF fallback font does not cover ASCII and the overlay")


def _condition_fixture(tmp_path, order, defect=None):
    source, reference = _fixture(tmp_path)
    overlay = "=" + SLASH if order == "equals-first" else SLASH + "="
    font = _overlay_font()
    with fitz.open(source) as doc:
        page = doc[0]
        writer = fitz.TextWriter(page.rect)
        writer.append((24, 61), "=", font=font, fontsize=10)
        writer.append((37, 61), "e", font=font, fontsize=10)
        x, y = (49 if defect == "small-gap" else 62), (68 if defect == "wrong-baseline" else 61)
        left = [(0, "("), (6, "x")]
        if defect == "two-relations":
            left += [(13, "<"), (20, "y")]
        at = 28 if defect == "two-relations" else 14
        chars = left + [(at, char) for char in overlay] + [(at + 9, "-"), (at + 14, "3"), (at + 21, ")")]
        for dx, char in chars:
            writer.append((x + dx, y), char, font=font, fontsize=10)
        writer.write_text(page)
        doc.saveIncr()
    data = json.loads(reference.read_bytes())
    data["source_sha256"] = file_sha256(source)
    witness = data["witnesses"][0]
    witness.update(bbox=[8, 9, 125, 76], expected="abcd==e" + "".join(c for _, c in chars))
    tree = witness["structure"]["tree"]
    tree["operands"].append(_glyph("e", [36, 49, 44, 65]))
    tree.update(relations=["=", "="], breaks=[1], condition={
        "kind": "chain", "breaks": [], "condition": None, "relations": ["≠"],
        "operands": [
            _glyph("x", [x + 5, y - 12, x + 13, y + 4]),
            {"kind": "glyph_run", "tokens": ["-", "3"], "bbox": [x + at + 8, y - 12, x + at + 20, y + 4]},
        ],
    })
    reference.write_text(json.dumps(data), encoding="utf-8")
    return source, reference


@pytest.mark.parametrize("order", ["equals-first", "slash-first"])
def test_wrapped_chain_with_split_condition_through_cli(tmp_path, order):
    source, reference = _condition_fixture(tmp_path, order)
    quality = _run(tmp_path, source, reference)
    (row,) = quality["reference_checks"]
    assert row["mapping"] == row["literal"] == row["structural"] == "PASS"
    receipt = row["reconstruction"]
    assert receipt["expression"] == EXPRESSION
    assert receipt["tree"]["breaks"] == [1]
    (relation,) = receipt["tree"]["condition"]["relations"]
    assert relation["anchor"] == relation["glyphs"][order == "slash-first"]
    validate_sidecar("scientific-quality.json", quality)
    for attack, message in ATTACKS.items():
        edited = copy.deepcopy(quality)
        item = edited["reference_checks"][0]["reconstruction"]
        tree = item["tree"]
        opening = tree["fences"][0]
        relation = tree["condition"]["relations"][0]
        slash = next(i for i in relation["glyphs"] if i != relation["anchor"])
        if attack == "missing-fences":
            tree["fences"] = []
        elif attack == "reused-fence":
            tree["fences"][1] = opening
        elif attack == "reused-relation":
            tree["relations"][1] = tree["relations"][0]
        elif attack == "anchor":
            relation["anchor"] = slash
        elif attack == "detached-overlay":
            item["glyph_layout"][slash][0] += 1
        elif attack == "align":
            # 0.2 em: just outside the 0.15 em alignment tolerance.
            item["glyph_layout"][tree["relations"][1]["anchor"]][0] += 2
        elif attack == "baseline":
            item["glyph_layout"][tree["fences"][1]][1] += 2
        elif attack == "qualifier-row":
            # Move the whole qualifier together, so only its relation to the
            # final chain baseline changes.
            inner = {*tree["fences"], *relation["glyphs"]}
            inner.update(i for node in tree["condition"]["operands"] for i in node["glyphs"])
            for i in inner:
                item["glyph_layout"][i][1] += 2
        else:
            final = tree["operands"][-1]["glyphs"][-1]
            item["glyph_bounds"][opening][0] = item["glyph_bounds"][final][2] + 1
        with pytest.raises(ValueError, match=message):
            fraction_source_parts(edited, edited["reference_checks"][0])
        with pytest.raises(ValueError):
            validate_sidecar("scientific-quality.json", edited)


@pytest.mark.parametrize("defect", ["small-gap", "wrong-baseline", "two-relations"])
def test_ambiguous_condition_withholds_chain_through_cli(tmp_path, defect):
    source, reference = _condition_fixture(tmp_path, "equals-first", defect)
    (row,) = _run(tmp_path, source, reference)["reference_checks"]
    assert row["mapping"] == row["literal"] == "PASS"
    assert row["structural"] == "NOT VERIFIED"
    assert row["reconstruction"] is None
