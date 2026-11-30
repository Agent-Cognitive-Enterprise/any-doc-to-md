"""Publish opt-in CLI results atomically without reusing an output tree."""

import json
import shutil
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory

from anydoc2md._publish_directory import publish_directory
from anydoc2md.extraction import ExtractionOptions
from anydoc2md.format_converters._pdf_extract import VISUAL_RECEIPT
from anydoc2md.format_converters.tournament.orchestrator import run_full_tournament
from anydoc2md.output_qa.strict_images import validate_image_free
from anydoc2md.settings import AUDIT_MODE_LIGHT

_RESULT = "anydoc2md-result.json"


def convert_isolated(
    args: Namespace, options: ExtractionOptions, adapters: list[str] | None
) -> dict:
    destination = args.output_dir.absolute()
    staging = args.staging_dir
    if staging is not None and staging.resolve().is_relative_to(destination.resolve()):
        raise ValueError("Opt-in staging must be outside the destination")
    _require_available(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".anydoc2md-", dir=destination.parent) as work:
        workspace = Path(work)
        result = run_full_tournament(
            args.source,
            staging or workspace / "staging",
            adapters,
            audit_mode=args.audit_mode or AUDIT_MODE_LIGHT,
            paragraph_repair=args.paragraph_repair,
            timeout_s=args.timeout_s,
            options=options,
        )
        publish = workspace / "publish"
        publish.mkdir()
        if result.winner_staging_dir is not None:
            winner = result.winner_staging_dir
            if options.omit_images:
                validate_image_free(winner)
            shutil.copyfile(winner / "index.md", publish / "index.md")
            if (winner / VISUAL_RECEIPT).is_file():
                shutil.copyfile(winner / VISUAL_RECEIPT, publish / VISUAL_RECEIPT)
            if not options.omit_images and (winner / "images").is_dir():
                shutil.copytree(winner / "images", publish / "images")
        payload = result.to_dict()
        quality = [
            item.staging_dir / "scientific-quality.json"
            for item in result.adapter_results
            if item.succeeded
            and (item.staging_dir / "scientific-quality.json").is_file()
        ]
        if quality:
            shutil.copyfile(quality[0], publish / "scientific-quality.json")
        payload["diagnostic_completed"] = bool(quality)
        if staging is None:
            payload["winner_staging_dir"] = None
            for item in payload["adapter_results"]:
                item["staging_dir"] = None
        (publish / _RESULT).write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if options.omit_images:
            validate_image_free(
                publish,
                frozenset(
                    {"index.md", _RESULT, "scientific-quality.json", VISUAL_RECEIPT}
                ),
            )
        publish_directory(publish, destination)
        return payload


def _require_available(destination: Path) -> None:
    if destination.exists() or destination.is_symlink():
        raise ValueError(
            "Opt-in extraction needs a new output path; existing destination left unchanged"
        )
