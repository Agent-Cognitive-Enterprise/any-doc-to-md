"""
In-house adapter — wraps the existing format_converters (pdf/docx/html/txt).

This is a first-class tournament candidate, not a fallback.  It uses the same
staging_dir layout as external adapters so the tournament can treat all results
uniformly.
"""
from __future__ import annotations

import time
from pathlib import Path

from anydoc2md.extraction import DEFAULT_EXTRACTION, ExtractionOptions, supports_options
from anydoc2md.format_converters import get_converter, pdf_converter
from anydoc2md.format_converters.adapters.base import AdapterResult, error_result
from anydoc2md.format_converters.adapters.image_utils import annotate_image_dimensions
from anydoc2md.format_converters._scientific_worker import run_scientific_worker
from anydoc2md.scientific_budget import ResourceExceeded
from anydoc2md.output_qa.strict_sidecars import InvalidStrictSidecar

METHOD_NAME = "inhouse"
METHOD_VERSION = "1.0"

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".html", ".htm", ".txt", ".text"}


def supports(source_path: Path) -> bool:
    return source_path.suffix.lower() in SUPPORTED_EXTENSIONS


def run(
    source_path: Path,
    staging_dir: Path,
    *,
    timeout_s: int = 0,
    options: ExtractionOptions = DEFAULT_EXTRACTION,
) -> AdapterResult:
    """
    Convert source_path using the existing in-house converter pipeline.

    Writes index.md + images/ into staging_dir.
    """
    staging_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()

    if not supports_options(METHOD_NAME, METHOD_VERSION, source_path, options):
        return error_result(
            METHOD_NAME, METHOD_VERSION, "", staging_dir, 0,
            "Extraction options are not qualified for this format", status="incompatible",
        )

    if not supports(source_path):
        return error_result(
            METHOD_NAME, METHOD_VERSION, "",
            staging_dir, 0,
            f"Unsupported extension: {source_path.suffix}",
            status="unsupported",
        )

    try:
        converter = get_converter(source_path)
        if options.scientific:
            run_scientific_worker(source_path, staging_dir, options, timeout_s)
        elif converter is pdf_converter:
            converter.convert(source_path, staging_dir, options=options)
        else:
            converter.convert(source_path, staging_dir)
        timing_ms = int((time.monotonic() - t0) * 1000)
    except Exception as exc:
        timing_ms = int((time.monotonic() - t0) * 1000)
        return error_result(
            METHOD_NAME, METHOD_VERSION,
            f"inhouse.convert({source_path.name})",
            staging_dir, timing_ms, str(exc),
            status=_error_status(exc),
        )

    if not options.omit_images:
        annotate_image_dimensions(staging_dir)

    result = AdapterResult(
        method_name=METHOD_NAME,
        method_version=METHOD_VERSION,
        command_invoked=f"inhouse.convert({source_path.name})",
        exit_code=0,
        staging_dir=staging_dir,
        timing_ms=timing_ms,
        status="ok",
        strict_output=options.omit_images,
    )
    result.save_result_json()
    return result


def _error_status(error: Exception) -> str:
    if isinstance(error, ResourceExceeded):
        return "resource_exceeded"
    if isinstance(error, InvalidStrictSidecar):
        return "output_rejected"
    return "error"
