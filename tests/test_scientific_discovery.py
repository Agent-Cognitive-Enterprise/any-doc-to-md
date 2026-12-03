"""Native, no-reference discovery through the scientific CLI."""

import copy
import json
from pathlib import Path

import fitz
import pytest

from anydoc2md.cli import main
from anydoc2md.output_qa.scientific_fixed_point import quantise_box
from anydoc2md.output_qa.strict_sidecars import validate_sidecar

from .test_scientific_chain import _fixture


def _run(tmp_path, source):
    target = tmp_path / "diagnostic"
    staging = tmp_path / "staging"
    assert main([
        "convert", str(source), "--scientific", "--no-images", "--discover-math",
        "--staging-dir", str(staging), "--output-dir", str(target),
    ]) == 1
    assert not (target / "index.md").exists()
    receipt = json.loads((target / "scientific-quality.json").read_bytes())
    assert not receipt["reference_checks"] and receipt["reference_sha256"] is None
    assert not receipt["consumer_eligible"] and not receipt["receipt_math_emitted"]
    assert receipt["statistics"]["page_renders"] == receipt["statistics"]["image_bytes_exported"] == 0
    rows = [r for r in receipt["regions"] if "proposal" in r]
    assert all(r["status"] == "NOT VERIFIED" for r in rows)
    staged = next(staging.rglob("index.md")).read_bytes()
    return receipt, rows, staged


def _literal(row, staged):
    return "".join(staged[a:b].decode("utf-8") for a, b in row["proposal"]["glyph_ranges"])


def test_discovery_separates_inline_formulas_prose_tags_and_table(tmp_path):
    source = tmp_path / "source.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=310, height=195)
        page.insert_text((20, 25), "Compare x+1 and y-2. Data-driven methods")
        page.insert_text((20, 52), "a=b")
        page.insert_text((220, 52), "(17)")
        for y in (70, 88, 106):
            page.draw_line((18, y), (155, y))
        for x in (18, 70, 155):
            page.draw_line((x, 70), (x, 106))
        page.insert_text((28, 83), "p=q")
        page.insert_text((28, 101), "r=s")
        page.insert_text((55, 143), "u=v")
        page.draw_line((38, 125), (95, 160))
        doc.save(source)
    receipt, rows, staged = _run(tmp_path, source)
    by_text = {_literal(r, staged): r["proposal"] for r in rows}
    assert set(by_text) == {"x+1", "y-2", "a=b", "u=v"}
    assert by_text["x+1"]["layout"] == by_text["y-2"]["layout"] == "inline"
    assert by_text["a=b"]["layout"] == "display"
    assert by_text["u=v"]["parse_status"] == "abstained"
    assert any("table_grid_candidate" in r["reasons"] for r in receipt["regions"])
    assert by_text["x+1"]["expression"] == "$x + 1$"


@pytest.mark.parametrize("defect", [None, "bar"])
def test_discovered_spatial_chain_uses_compositional_parser(tmp_path, defect):
    source, _ = _fixture(tmp_path, defect)
    receipt, rows, staged = _run(tmp_path, source)
    (row,) = rows
    assert _literal(row, staged) == "abcd="
    if defect:
        assert row["proposal"]["parse_status"] == "abstained"
    else:
        assert row["proposal"]["expression"] == r"$\frac{a}{b} = \frac{c}{d}$"
        assert len(row["proposal"]["rule_ids"]) == 2
    edited = copy.deepcopy(receipt)
    forged = next(r for r in edited["regions"] if "proposal" in r)
    forged["status"] = "PASS"
    with pytest.raises(ValueError):
        validate_sidecar("scientific-quality.json", edited)


def test_discovery_disallows_reference_input(tmp_path, capsys):
    source, reference = _fixture(tmp_path)
    target = Path(tmp_path / "output")
    assert main([
        "convert", str(source), "--scientific", "--no-images", "--discover-math",
        "--scientific-reference", str(reference), "--output-dir", str(target),
    ]) == 2
    assert "without references" in capsys.readouterr().err
    assert not target.exists()


def test_oversized_operator_run_abstains_and_later_page_survives(tmp_path):
    source = tmp_path / "separators.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=1600, height=100)
        page.insert_text((20, 25), "Ordinary prose before the separator.")
        page.insert_text((20, 50), "-" * 300, fontname="cour", fontsize=7)
        page = doc.new_page()
        page.insert_text((20, 30), "x=2")
        doc.save(source)
    receipt, rows, staged = _run(tmp_path, source)
    assert receipt["contract"] == "scientific-quality-6"
    result = json.loads((tmp_path / "diagnostic" / "anydoc2md-result.json").read_bytes())
    assert result["selection"]["disqualified"] == {
        "inhouse": "Scientific fidelity unresolved (NOT VERIFIED)",
    }
    long, after = rows
    assert long["page"] == 1 and long["reasons"][-1] == "proposal_glyph_limit"
    assert long["bbox"][2] - long["bbox"][0] > 1000
    assert long["proposal"] == {
        "layout": "display", "glyph_count": 300, "glyph_ranges": [], "glyph_bounds_cpt": [],
        "box_cpt": quantise_box(long["bbox"]),
        "rule_ids": [], "parse_status": "abstained", "expression": None,
    }
    assert after["page"] == 2 and _literal(after, staged) == "x=2"
    assert after["proposal"]["expression"] == "$x = 2$"


def test_native_continuation_and_detached_greater_equal_condition(tmp_path):
    source = tmp_path / "condition.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=190, height=120)
        writer, font = fitz.TextWriter(page.rect), fitz.Font("cjk")
        for x, y, text in [
            (25, 35, "a"), (34, 35, "="), (43, 35, "b"),
            (34, 55, "="), (43, 55, "c"), (95, 55, "(x ≥ 0)"),
        ]:
            writer.append((x, y), text, font=font, fontsize=10)
        writer.write_text(page)
        doc.save(source)
    _, rows, staged = _run(tmp_path, source)
    (row,) = rows
    assert _literal(row, staged) == "a=b=c(x≥0)"
    assert row["proposal"]["expression"] == r"$a = b = c\quad (x \ge 0)$"


@pytest.mark.parametrize("qualified", [False, True])
def test_native_therefore_marker_is_preserved_only_without_condition(tmp_path, qualified):
    source = tmp_path / "conclusion.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=360, height=150)
        writer, font = fitz.TextWriter(page.rect), fitz.Font("cjk")
        writer.append((25, 35), "∴ x = 13", font=font, fontsize=10)
        if qualified:
            writer.append((95, 35), "(x ≥ 0)", font=font, fontsize=10)
        writer.write_text(page)
        doc.save(source)
    receipt, rows, staged = _run(tmp_path, source)
    (row,) = rows
    assert _literal(row, staged) == "∴x=13" + ("(x≥0)" if qualified else "")
    assert row["proposal"]["expression"] == (None if qualified else r"$\therefore x = 13$")
    assert receipt["contract"] == "scientific-quality-6"
    validate_sidecar("scientific-quality.json", receipt)
