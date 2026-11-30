"""Instrument the same public CLI in both an extracted baseline and the working tree."""

import argparse
import json
import time
from pathlib import Path
from threading import Event, Thread
from unittest.mock import patch

import fitz
import requests

from anydoc2md.cli import main


def instrument(source: Path, work: Path, mode: str) -> dict:
    work.mkdir()
    destination = work / "result"
    arguments = [
        "convert",
        str(source),
        "-o",
        str(destination),
        "--audit-mode",
        "light",
        "--adapter",
        "inhouse",
        "--staging-dir",
        str(work / "staging"),
    ]
    if mode != "default":
        arguments.append("--no-images")
    if mode == "scientific":
        arguments.append("--scientific")
    counters = {
        "extract_image_calls": 0,
        "extract_image_bytes": 0,
        "text_image_payload_bytes": 0,
        "page_renders": 0,
        "network_requests": 0,
        "sampled_peak_job_bytes": 0,
    }
    original_text = fitz.Page.get_text
    original_extract = fitz.Document.extract_image
    original_render = fitz.Page.get_pixmap
    finished = Event()

    def extract(doc, *args, **kwargs):
        counters["extract_image_calls"] += 1
        result = original_extract(doc, *args, **kwargs)
        counters["extract_image_bytes"] += (
            len(result.get("image", b"")) if result else 0
        )
        return result

    def get_text(page, option="text", *args, **kwargs):
        result = original_text(page, option, *args, **kwargs)
        if isinstance(result, dict):
            counters["text_image_payload_bytes"] += sum(
                len(block.get("image", b""))
                for block in result.get("blocks", [])
                if block.get("type") == 1
            )
        return result

    def forbid(*args, **kwargs):
        counters["network_requests"] += 1
        raise RuntimeError("Network forbidden in this measurement")

    def render(*args, **kwargs):
        counters["page_renders"] += 1
        return original_render(*args, **kwargs)

    def sample():
        while True:
            total = 0
            for path in work.rglob("*"):
                try:
                    if path.is_file():
                        total += path.stat().st_size
                except FileNotFoundError:
                    continue
            counters["sampled_peak_job_bytes"] = max(
                total, counters["sampled_peak_job_bytes"]
            )
            if finished.wait(0.005):
                return

    worker = Thread(target=sample)
    worker.start()
    start, cpu = time.perf_counter(), time.process_time()
    try:
        with (
            patch.object(fitz.Document, "extract_image", extract),
            patch.object(fitz.Page, "get_text", get_text),
            patch.object(fitz.Page, "get_pixmap", render),
            patch.object(requests.sessions.Session, "request", forbid),
        ):
            code = main(arguments)
    finally:
        finished.set()
        worker.join()
    elapsed = time.perf_counter() - start
    markdown = destination / "index.md"
    receipt = json.loads((destination / "anydoc2md-result.json").read_bytes())
    with fitz.open(source) as doc:
        pages = len(doc)
    return {
        "mode": mode,
        "exit_code": code,
        "pages": pages,
        "cli_wall_s": elapsed,
        "pages_per_cli_second": pages / elapsed,
        "process_cpu_s": time.process_time() - cpu,
        "promoted_markdown_bytes": markdown.stat().st_size if markdown.exists() else 0,
        "diagnostic_markdown_bytes": sum(
            path.stat().st_size
            for path in (work / "staging").glob("job-*/inhouse/index.md")
        )
        if mode == "scientific"
        else 0,
        "promoted_image_bytes": sum(
            p.stat().st_size for p in (destination / "images").glob("*") if p.is_file()
        ),
        "retained_job_bytes": sum(
            p.stat().st_size for p in work.rglob("*") if p.is_file()
        ),
        "adapters_invoked": sum(
            bool(row["command_invoked"]) for row in receipt["adapter_results"]
        ),
        **counters,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("job", type=Path)
    parser.add_argument("mode", choices=("default", "strict", "scientific"))
    args = parser.parse_args()
    print(json.dumps(instrument(args.source, args.job, args.mode), sort_keys=True))
