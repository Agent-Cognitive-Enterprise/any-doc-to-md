"""Publish opt-in CLI results atomically without reusing an output tree."""

import json
import shutil
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory

from anydoc2md._publish_directory import publish_directory
from anydoc2md.extraction import ExtractionOptions
from anydoc2md.format_converters._pdf_extract import VISUAL_RECEIPT
from anydoc2md.format_converters._pdf_scientific import QUALITY_FILE
from anydoc2md.format_converters._pdf_scientific_geometry import file_sha256
from anydoc2md.format_converters.tournament.orchestrator import run_full_tournament
from anydoc2md.output_qa.scientific_reconstruction import expression_operands
from anydoc2md.output_qa.scientific_polynomial import parse_expression
from anydoc2md.output_qa.strict_images import read_strict_sidecar, validate_image_free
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
        payload["contract"] = "strict-tournament-1"
        # Judge prose and remediation details are API diagnostics, not publishable strict artifacts.
        payload["judge_verdict"] = payload["remediation_plan"] = None
        for row in payload["audit_history"]:
            row.pop("verdict")
        payload["diagnostic_completed"] = False
        if options.scientific and result.output_validation_error is None:
            _publish_diagnostic(result, publish, payload)
        if staging is None:
            payload["winner_staging_dir"] = None
            for item in payload["adapter_results"]:
                item["staging_dir"] = None
        (publish / _RESULT).write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if options.omit_images:
            validate_image_free(
                publish,
                frozenset({"index.md", _RESULT, QUALITY_FILE, VISUAL_RECEIPT}),
            )
        publish_directory(publish, destination)
        return payload


def _publish_diagnostic(result, destination: Path, payload: dict) -> None:
    for item, row in zip(
        result.adapter_results, payload["adapter_results"], strict=True
    ):
        if item.status != "ok":
            continue
        try:
            validate_image_free(item.staging_dir)
            path = item.staging_dir / QUALITY_FILE
            raw = path.read_bytes()
            quality = read_strict_sidecar(path, raw)
            _verify_diagnostic_binding(quality, item.markdown_path)
        except (OSError, ValueError) as exc:
            reason = (
                str(exc)
                if isinstance(exc, ValueError)
                else "Scientific diagnostic is incomplete"
            )
            row.update(status="output_rejected", error_message=reason)
            payload["output_validation_error"] = reason
            return
        (destination / QUALITY_FILE).write_bytes(raw)
        payload["diagnostic_completed"] = True
        return


def _verify_diagnostic_binding(quality: dict, markdown: Path) -> None:
    if quality["diagnostic_markdown_sha256"] != file_sha256(markdown):
        raise ValueError("Scientific receipt does not match staged diagnostic Markdown")
    size = markdown.stat().st_size
    with markdown.open("rb") as source:
        for check in quality["reference_checks"]:
            reconstruction = check.get("reconstruction")
            if reconstruction is None:
                continue
            start, end = reconstruction["literal_output_range"]
            if end > size or end - start > 128:
                raise ValueError(
                    "Scientific reconstruction has an invalid staged byte range"
                )
            source.seek(start)
            literal = "".join(source.read(end - start).decode("utf-8").split())
            kind = reconstruction["kind"]
            if kind == "polynomial":
                parsed = parse_expression(reconstruction["expression"])
                if parsed is None or literal.replace("\u2212", "-") != parsed.literal:
                    raise ValueError("Scientific polynomial does not match staged Markdown")
                continue
            left, right = expression_operands(kind, reconstruction["expression"])
            separator = "" if kind == "raised_power" else "=\u0338"
            if literal != left + separator + right:
                raise ValueError(
                    "Scientific reconstruction operands do not match staged Markdown"
                )


def _require_available(destination: Path) -> None:
    if destination.exists() or destination.is_symlink():
        raise ValueError(
            "Opt-in extraction needs a new output path; existing destination left unchanged"
        )
