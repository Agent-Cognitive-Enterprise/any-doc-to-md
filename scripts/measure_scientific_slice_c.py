"""Generate bounded scientific resource fixtures and measure supervised CLI jobs."""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import fitz


def fixture(path: Path, pages: int, drawings: int) -> None:
    with fitz.open() as pdf:
        for _ in range(pages):
            page = pdf.new_page()
            page.insert_text(
                (55, 65), "Scientific resource fixture with one authored text layer."
            )
            shape = page.new_shape()
            for index in range(drawings):
                x, y = 40 + (index % 100) * 5, 95 + (index // 100) * 5
                shape.draw_rect(fitz.Rect(x, y, x + 2, y + 2))
                shape.finish(color=None, fill=(0, 0, 0))
            shape.commit()
        pdf.save(path)


def measure(work: Path, pages: int, drawings: int) -> dict:
    work.mkdir()
    fixture(work / "stress.pdf", pages, drawings)
    peak = 0
    end = threading.Event()

    def sample():
        nonlocal peak
        while not end.wait(0.01):
            size = 0
            for directory, _, filenames in os.walk(work):
                for name in filenames:
                    try:
                        size += (Path(directory) / name).stat().st_size
                    except FileNotFoundError:
                        pass
            peak = max(peak, size)

    sampler = threading.Thread(target=sample)
    sampler.start()
    start = time.monotonic()
    try:
        with (
            (work / "stdout.log").open("wb") as stdout,
            (work / "stderr.log").open("wb") as stderr,
        ):
            process = subprocess.run(
                [
                    "/usr/bin/time",
                    "-v",
                    "-o",
                    str(work / "resources.txt"),
                    sys.executable,
                    "-m",
                    "anydoc2md",
                    "convert",
                    str(work / "stress.pdf"),
                    "--no-images",
                    "--scientific",
                    "-o",
                    str(work / "result"),
                    "--staging-dir",
                    str(work / "staging"),
                    "--audit-mode",
                    "light",
                    "--json",
                ],
                stdout=stdout,
                stderr=stderr,
                check=False,
            )
    finally:
        end.set()
        sampler.join()
    result = json.loads((work / "result/anydoc2md-result.json").read_bytes())
    quality = work / "result/scientific-quality.json"
    stats = json.loads(quality.read_bytes())["statistics"] if quality.is_file() else {}
    return {
        "pages": pages,
        "drawings_per_page": drawings,
        "elapsed_s": round(time.monotonic() - start, 3),
        "exit_code": process.returncode,
        "worker_status": result["adapter_results"][0]["status"],
        "adapter_timing_ms": result["adapter_results"][0]["timing_ms"],
        "sampled_peak_files_bytes": peak,
        "receipt_bytes": quality.stat().st_size if quality.is_file() else 0,
        "region_count": stats.get("region_count", 0),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("pages", type=int)
    parser.add_argument("drawings", type=int)
    args = parser.parse_args()
    print(
        json.dumps(
            measure(args.work.absolute(), args.pages, args.drawings), sort_keys=True
        )
    )
