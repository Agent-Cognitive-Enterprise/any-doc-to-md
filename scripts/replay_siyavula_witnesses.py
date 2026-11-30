"""Replay pinned development witnesses only; this is not a conversion rule."""
import argparse
import json
from pathlib import Path

from anydoc2md.cli import main
from anydoc2md.format_converters._pdf_scientific_geometry import file_sha256, iter_geometry

SUBSET = "6bdab4c0a7a205b72086fb7831d7ce7b5fa16a1b14797f3fcc4f282772bd10f5"
ORIGINAL = "c85561eca415a2c4288388f313e0a62a5a25fc8a21c12b7351e13866cfe4453c"
PAGE_MAP = (39, 40, 41, 42, 43, 44, 121, 158)
REFERENCE_ROWS = [
    ("p41-raised-powers", 3, [209, 110.5, 346, 129.5],
     "= (2t + 5p)(4t^2 − 10tp + 25p^2)",
     ["both final powers attach to their own operands"]),
    ("p42-fraction", 4, [256, 244, 291, 272],
     r"\frac{x^2 + 3x}{x + 3}",
     ["numerator is above the bar; denominator is below"]),
    ("p42-inequality", 4, [244, 338, 342, 363],
     "x + 3\n= x\n(x ≠ −3)",
     ["negated equality and signed value form a condition"]),
]


def replay(original: Path, subset: Path, work: Path) -> None:
    if (file_sha256(original), file_sha256(subset)) != (ORIGINAL, SUBSET):
        raise ValueError("This replay requires the exact sealed original and development subset")
    work.mkdir()
    witnesses = work / "reference.json"
    witnesses.write_text(json.dumps({
        "contract": "scientific-source-reference-1", "annotation_version": 1,
        "source_sha256": SUBSET,
        "witnesses": [
            {"id": name, "page": page, "bbox": bbox, "expected": expected,
             "evidence_type": "rendered_source", "qualifiers": [],
             "annotation": f"Source-first witness, physical PDF page {PAGE_MAP[page - 1]}; reproduction guide",
             "interpretation": "The notation and grouping must survive extraction",
             "relationships": relationships}
            for name, page, bbox, expected, relationships in REFERENCE_ROWS
        ],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    with (work / "selected-geometry.jsonl").open("w", encoding="utf-8") as stream:
        for row in iter_geometry(subset):
            original_page = PAGE_MAP[row["page"] - 1]
            if original_page in {40, 41, 42, 121, 158}:
                stream.write(json.dumps(row | {
                    "original_pdf_page": original_page, "original_pdf_sha256": ORIGINAL,
                }, ensure_ascii=False) + "\n")
    out = work / "result"
    result = main(["convert", str(subset), "--no-images", "--scientific",
                   "--scientific-reference", str(witnesses), "--audit-mode", "light",
                   "--output-dir", str(out), "--staging-dir", str(work / "staging")])
    quality = json.loads((out / "scientific-quality.json").read_bytes())
    rows = {row["id"]: row["status"] for row in quality["reference_checks"]}
    assert result == 1 and not (out / "index.md").exists() and not quality["consumer_eligible"]
    print(json.dumps({"references": rows, "statistics": quality["statistics"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("original", type=Path)
    parser.add_argument("subset", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    replay(args.original, args.subset, args.work)
