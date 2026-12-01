"""Run scientific PDF processing in a supervised child, not an adapter thread."""

import json
import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from anydoc2md.extraction import ExtractionOptions
from anydoc2md.output_qa.strict_sidecars import InvalidStrictSidecar
from anydoc2md.scientific_budget import ResourceExceeded, ScientificBudget


def run_scientific_worker(
    source: Path, target: Path, options: ExtractionOptions, timeout: float
) -> None:
    payload = asdict(options)
    payload["reference"] = (
        str(options.reference.absolute()) if options.reference is not None else None
    )
    seconds = (
        min(timeout, options.budget.wall_seconds)
        if timeout > 0
        else options.budget.wall_seconds
    )
    package = Path(__file__).resolve().parents[2]
    env = _worker_environment(package)
    try:
        with TemporaryDirectory(prefix="adtm-worker-") as scratch:
            worker = subprocess.run(
                [
                    sys.executable,
                    "-P",
                    "-m",
                    __name__,
                    str(source.absolute()),
                    str(target.absolute()),
                    json.dumps(payload),
                ],
                cwd=scratch,
                env=env,
                capture_output=True,
                timeout=seconds,
                check=False,
            )
    except subprocess.TimeoutExpired as exc:
        # subprocess.run terminates and reaps the child before returning.
        raise ResourceExceeded(
            f"scientific worker terminated at {seconds}s deadline"
        ) from exc
    if worker.returncode in {3, 4}:
        raise ResourceExceeded(
            worker.stderr.decode("utf-8", errors="replace")[:300]
            or "scientific resource limit"
        )
    if worker.returncode == 5:
        raise InvalidStrictSidecar(
            worker.stderr.decode("utf-8", errors="replace").strip()[:300]
        )
    if worker.returncode != 0:
        errors = worker.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise ValueError(
            "scientific worker failed: "
            + (errors[-1][:240] if errors else str(worker.returncode))
        )


def _worker_environment(package: Path) -> dict[str, str]:
    # Keep deliberate absolute dependency roots (including wheel --target),
    # not implicit entries or the directory containing untrusted documents.
    cwd = Path.cwd().resolve()
    paths = [str(package)]
    for entry in os.environ.get("PYTHONPATH", "").split(os.pathsep):
        candidate = Path(entry)
        if candidate.is_absolute() and candidate.resolve() != cwd:
            paths.append(str(candidate.resolve()))
    return dict(os.environ, PYTHONPATH=os.pathsep.join(dict.fromkeys(paths)))


def main() -> int:
    from anydoc2md.format_converters.pdf_converter import convert

    source, directory, raw = sys.argv[1:]
    payload = json.loads(raw)
    payload["budget"] = ScientificBudget(**payload["budget"])
    payload["reference"] = (
        Path(payload["reference"]) if payload["reference"] is not None else None
    )
    options = ExtractionOptions(**payload)
    try:
        if sys.platform == "linux":
            import resource

            _, inherited_hard = resource.getrlimit(resource.RLIMIT_AS)
            limit = options.budget.worker_memory_bytes
            if inherited_hard != resource.RLIM_INFINITY:
                limit = min(limit, inherited_hard)
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        convert(Path(source), Path(directory), options=options)
    except ResourceExceeded as exc:
        print(str(exc), file=sys.stderr)
        return 3
    except MemoryError:
        print("scientific worker address-space limit exceeded", file=sys.stderr)
        return 4
    except InvalidStrictSidecar as exc:
        print(str(exc), file=sys.stderr)
        return 5
    except (OSError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
