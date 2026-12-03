"""Publish opt-in CLI results atomically without reusing an output tree."""

import json
import os
import shutil
import time
from argparse import Namespace
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from anydoc2md._publish_directory import publish_directory
from anydoc2md.extraction import ExtractionOptions
from anydoc2md.format_converters._pdf_extract import VISUAL_RECEIPT
from anydoc2md.format_converters._pdf_glyph_outlines import outline_binding_supported
from anydoc2md.format_converters._pdf_scientific import QUALITY_FILE
from anydoc2md.format_converters._pdf_scientific_geometry import file_sha256
from anydoc2md.format_converters._scientific_worker import run_scientific_worker
from anydoc2md.format_converters.tournament.orchestrator import run_full_tournament
from anydoc2md.output_qa.scientific_fraction_evidence import (
    GLYPH_RANGED,
    SPATIAL_RECEIPTS,
    verify_authored_spatial,
)
from anydoc2md.output_qa.scientific_spatial_receipt import fraction_source_parts
from anydoc2md.output_qa.scientific_discovery_receipt import verify_discovery_ranges
from anydoc2md.output_qa.scientific_reference import (
    Witness,
    parse_references,
    read_reference_bytes,
)
from anydoc2md.output_qa.scientific_reconstruction import expression_operands
from anydoc2md.output_qa.scientific_polynomial import parse_expression
from anydoc2md.output_qa.strict_images import read_strict_sidecar, validate_image_free
from anydoc2md.scientific_budget import ResourceExceeded
from anydoc2md.settings import AUDIT_MODE_LIGHT

_RESULT = "anydoc2md-result.json"


@dataclass(frozen=True)
class _FractionBinding:
    source: Path
    options: ExtractionOptions
    deadline: float
    source_sha256: str
    reference_sha256: str
    reference_bytes: bytes
    witnesses: dict[str, Witness]


def _pin_fraction_binding(
    source: Path, options: ExtractionOptions, timeout: float = 0
) -> _FractionBinding | None:
    reference = options.reference
    if not options.scientific or reference is None:
        return None
    seconds = (
        min(timeout, options.budget.wall_seconds)
        if timeout > 0
        else options.budget.wall_seconds
    )
    deadline = time.monotonic() + seconds
    if source.stat().st_size > options.budget.source_bytes:
        raise ResourceExceeded(
            f"Scientific source byte limit exceeded ({options.budget.source_bytes} bytes)"
        )
    source_digest = file_sha256(source)
    try:
        content = read_reference_bytes(reference, options.budget.receipt_bytes)
        witnesses, reference_digest = parse_references(content, source_digest)
    except ResourceExceeded:
        raise
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        raise ValueError(f"Could not pin scientific reference: {exc}") from exc
    return _FractionBinding(
        source.absolute(),
        options,
        deadline,
        source_digest,
        reference_digest,
        content,
        {item.identity: item for item in witnesses},
    )


def convert_isolated(
    args: Namespace, options: ExtractionOptions, adapters: list[str] | None
) -> dict:
    if options.scientific and os.environ.get("ADTM_REQUIRE_NATIVE_OUTLINE") == "1":
        if not outline_binding_supported():
            from fitz import VersionBind

            raise ValueError(f"Unqualified PyMuPDF binding {VersionBind}; native outline required")
    destination = args.output_dir.absolute()
    staging = args.staging_dir
    if staging is not None and staging.resolve().is_relative_to(destination.resolve()):
        raise ValueError("Opt-in staging must be outside the destination")
    _require_available(destination)
    binding = _pin_fraction_binding(args.source, options, args.timeout_s)
    if options.discover_math and args.source.stat().st_size > options.budget.source_bytes:
        raise ResourceExceeded("scientific source byte limit exceeded")
    discovery_source = file_sha256(args.source) if options.discover_math else None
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
            _publish_diagnostic(result, publish, payload, binding, discovery_source)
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


def _publish_diagnostic(result, destination: Path, payload: dict, binding=None, discovery_source=None) -> None:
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
            if quality["options"].get("discover_math") is not (
                True if discovery_source else None
            ) or (discovery_source and quality["source_sha256"] != discovery_source):
                raise ValueError("Scientific discovery receipt does not match requested source and mode")
            _verify_diagnostic_binding(quality, item.markdown_path, binding)
            _verify_fraction_geometry(quality, binding)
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


def _verify_fraction_geometry(quality: dict, binding: _FractionBinding | None) -> None:
    rows = quality["reference_checks"]
    if binding is None:
        if rows:
            raise ValueError("Scientific receipt contains unrequested source checks")
        return
    identities = {row["id"] for row in rows if isinstance(row["id"], str)}
    if len(identities) != len(rows) or identities != binding.witnesses.keys():
        raise ValueError(
            "Scientific receipt references do not match the pinned witness inventory"
        )
    # Worker spatial rows are never trusted. A forged literal or mapping
    # PASS on an unresolved row is indistinguishable from an honest one, and
    # a forged downgrade can hide a FAIL, so every spatial row is replayed.
    claimed = [
        row
        for row in rows
        if (structure := binding.witnesses[row["id"]].structure) is not None
        and structure.kind in SPATIAL_RECEIPTS
    ]
    if not claimed:
        return
    kinds = {binding.witnesses[row["id"]].structure.kind for row in claimed}
    family = next(iter(kinds)) if len(kinds) == 1 else "spatial"
    if (
        quality["source_sha256"] != binding.source_sha256
        or quality["reference_sha256"] != binding.reference_sha256
    ):
        raise ValueError(f"Scientific {family} geometry replay input identity mismatch")
    with TemporaryDirectory(prefix="adtm-fraction-replay-") as work:
        directory = Path(work)
        reference = directory / "pinned-reference.json"
        reference.write_bytes(binding.reference_bytes)
        target = directory / "replay"
        target.mkdir()
        remaining = binding.deadline - time.monotonic()
        if remaining <= 0:
            raise ResourceExceeded(
                f"Scientific {family} geometry replay exceeded the job deadline"
            )
        try:
            run_scientific_worker(
                binding.source,
                target,
                replace(binding.options, reference=reference),
                remaining,
            )
            path = target / QUALITY_FILE
            replay = read_strict_sidecar(path, path.read_bytes())
        except (OSError, ValueError) as exc:
            raise ValueError(
                f"Scientific {family} geometry replay failed: {exc}"
            ) from exc
    if (
        replay["source_sha256"] != binding.source_sha256
        or replay["reference_sha256"] != binding.reference_sha256
        or _exact(_replayed_evidence(replay)) != _exact(_replayed_evidence(quality))
    ):
        raise ValueError(
            f"Scientific {family} geometry replay disagrees with the staged witness"
        )


def _exact(value) -> str:
    # Type-exact: Python equality would accept True for 1 or 4.0 for 4.
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _replayed_evidence(quality: dict) -> dict:
    # The whole receipt is deterministic for pinned inputs except wall time,
    # so every row, page, region, option and provenance field is bound.
    statistics = {
        key: value
        for key, value in quality["statistics"].items()
        if key != "elapsed_ms"
    }
    return quality | {"statistics": statistics}


def _verify_diagnostic_binding(quality: dict, markdown: Path, binding=None) -> None:
    if quality["diagnostic_markdown_sha256"] != file_sha256(markdown):
        raise ValueError("Scientific receipt does not match staged diagnostic Markdown")
    size = markdown.stat().st_size
    with markdown.open("rb") as source:
        verify_discovery_ranges(quality, source, size)
        for check in quality["reference_checks"]:
            reconstruction = check.get("reconstruction")
            if reconstruction is None:
                continue
            if reconstruction["kind"] in SPATIAL_RECEIPTS:
                family = reconstruction["kind"]
                parts = []
                raw_parts = []
                for start, end in check["output_ranges"]:
                    if end > size or end - start > 512:
                        raise ValueError(f"Invalid staged {family} byte range")
                    source.seek(start)
                    literal = source.read(end - start).decode("utf-8")
                    raw_parts.append(literal)
                    parts.append("".join(literal.replace("\u2212", "-").split()))
                if tuple(parts) != fraction_source_parts(quality, check):
                    raise ValueError(
                        f"Scientific {family} does not match staged Markdown"
                    )
                if (
                    binding is None
                    or quality["source_sha256"] != binding.source_sha256
                    or quality["reference_sha256"] != binding.reference_sha256
                ):
                    raise ValueError(
                        f"Scientific {family} source or annotation was not pinned"
                    )
                verify_authored_spatial(check, binding.witnesses.get(check["id"]))
                separator = "" if family in GLYPH_RANGED else "\n\n"
                if separator.join(raw_parts) != binding.witnesses[check["id"]].expected:
                    raise ValueError(
                        f"Scientific {family} literal does not match the pinned source annotation"
                    )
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
                    raise ValueError(
                        "Scientific polynomial does not match staged Markdown"
                    )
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
