"""
QA runner — executes all checks and produces a QAReport.

Usage (CLI):
    python -m anydoc2md.output_qa.runner <staging_dir> [source_file]

JSON report is written to stdout; exit code 1 on any failure.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

from anydoc2md.extraction import DEFAULT_EXTRACTION, ExtractionOptions
from anydoc2md.output_qa.checks import (
    CheckResult,
    check_box_title_precedes_content,
    check_caption_near_image,
    check_image_count_match,
    check_image_size_plausible,
    check_images_locally_resolvable,
    check_no_double_bullets,
    check_no_repeated_headings,
    check_paragraph_not_row_sliced,
    check_numbered_list_sequential,
    check_heading_not_fragmented,
    check_text_coverage,
)
from anydoc2md.project_extensions import load_qa_extension
from anydoc2md.output_qa.text_integrity import check_text_integrity

_LAYER1_CHECKS_MD_ONLY = [
    check_text_integrity,
    check_no_double_bullets,
    check_numbered_list_sequential,
    check_heading_not_fragmented,
    check_caption_near_image,
    check_box_title_precedes_content,
    check_image_size_plausible,
    check_no_repeated_headings,
    check_paragraph_not_row_sliced,
]

# Takes (md_text, staging_dir)
_LAYER1_CHECKS_WITH_DIR = [
    check_images_locally_resolvable,
]

# Takes (md_text, source_path)
_LAYER2_CHECKS = [
    check_image_count_match,
    check_text_coverage,
]


@dataclass
class QAReport:
    staging_dir: str
    source: str
    checks: list[CheckResult]

    @property
    def passed(self) -> bool:
        return all(c.status != "fail" for c in self.checks)

    @property
    def failed(self) -> list[CheckResult]:
        return [c for c in self.checks if c.status == "fail"]

    @property
    def warned(self) -> list[CheckResult]:
        return [c for c in self.checks if c.status == "warn"]

    def to_dict(self) -> dict:
        return {
            "staging_dir": self.staging_dir,
            "source": self.source,
            "passed": self.passed,
            "summary": {
                "pass": sum(1 for c in self.checks if c.status == "pass"),
                "warn": sum(1 for c in self.checks if c.status == "warn"),
                "fail": sum(1 for c in self.checks if c.status == "fail"),
            },
            "checks": [c.to_dict() for c in self.checks],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


def run_all(
    staging_dir: Path,
    source_path: Path | None = None,
    *,
    md_file: Path | None = None,
    options: ExtractionOptions = DEFAULT_EXTRACTION,
) -> QAReport:
    """
    Run all applicable QA checks.

    Layer 1 checks always run (index.md + staging_dir).
    Layer 2 checks run only when source_path is provided.
    When md_file is given, that file is read for markdown text instead of
    staging_dir/index.md (useful for scoring index_fixed.md).
    """
    effective_md = md_file if md_file is not None else staging_dir / "index.md"
    if not effective_md.exists():
        raise FileNotFoundError(f"{effective_md.name} not found in {staging_dir}")

    md_text = effective_md.read_text(encoding="utf-8")
    if options.omit_images:
        return _run_strict(staging_dir, source_path, md_text)
    results: list[CheckResult] = []
    extension = load_qa_extension(staging_dir)
    disabled_checks = extension.disabled_checks

    for fn in _LAYER1_CHECKS_MD_ONLY:
        if fn.__name__ in disabled_checks:
            continue
        results.append(fn(md_text))

    for fn in _LAYER1_CHECKS_WITH_DIR:
        if fn.__name__ in disabled_checks:
            continue
        results.append(fn(md_text, staging_dir))

    if source_path is not None:
        for fn in _LAYER2_CHECKS:
            if fn.__name__ in disabled_checks:
                continue
            results.append(fn(md_text, source_path))

    for message in extension.load_errors:
        results.append(
            CheckResult(
                name="qa_extension_loader",
                layer=1,
                status="warn",
                message=message,
            )
        )

    for fn in extension.md_only_checks:
        results.append(fn(md_text))

    for fn in extension.md_with_dir_checks:
        results.append(fn(md_text, staging_dir))

    if source_path is not None:
        for fn in extension.source_checks:
            results.append(fn(md_text, source_path))

    return QAReport(
        staging_dir=str(staging_dir),
        source=str(source_path) if source_path else "",
        checks=results,
    )


def _run_strict(staging_dir: Path, source: Path | None, text: str) -> QAReport:
    image_only = (check_caption_near_image, check_image_size_plausible)
    checks = [check(text) for check in _LAYER1_CHECKS_MD_ONLY if check not in image_only]
    skipped = [("caption_near_image", 1), ("image_size_plausible", 1), ("images_locally_resolvable", 1)]
    if source is not None:
        checks.append(check_text_coverage(text, source))
        skipped.append(("image_count_match", 2))
    for name, layer in skipped:
        checks.append(CheckResult(name, layer, "not_applicable", "Illustrations intentionally omitted."))
    return QAReport(str(staging_dir), str(source) if source else "", checks)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m anydoc2md.output_qa.runner <staging_dir> [source_file]",
              file=sys.stderr)
        sys.exit(1)

    staging_dir = Path(sys.argv[1])
    source_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    report = run_all(staging_dir, source_path)
    print(report.to_json())
    sys.exit(0 if report.passed else 1)


if __name__ == "__main__":
    main()
