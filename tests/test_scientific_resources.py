import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fitz
import pytest

import anydoc2md
from anydoc2md import ExtractionOptions
from anydoc2md.format_converters._scientific_worker import run_scientific_worker
from anydoc2md.format_converters.tournament.orchestrator import run_full_tournament
from anydoc2md.scientific_budget import ResourceExceeded, ScientificBudget


def _fixture(path, pages, drawings):
    with fitz.open() as doc:
        for _ in range(pages):
            page = doc.new_page()
            page.insert_text(
                (55, 66), "Source text is present on this scientific resource fixture."
            )
            shape = page.new_shape()
            for index in range(drawings):
                x = 80 + index * 3
                shape.draw_rect(fitz.Rect(x, 100, x + 2, 105))
                shape.finish(color=None, fill=(0, 0, 0))
            shape.commit()
        doc.save(path)


@pytest.mark.parametrize(
    "limit", ["pages", "page_items", "receipt_bytes", "scratch_bytes"]
)
def test_worker_budget_refuses_without_selected_output(tmp_path, limit):
    source = tmp_path / "source.pdf"
    _fixture(source, 3, 8)
    budget = ScientificBudget(**{limit: 2})
    result = run_full_tournament(
        source,
        tmp_path / "jobs",
        options=ExtractionOptions("omit_strict", "scientific", budget=budget),
    )
    assert not result.winner and not result.promoted
    (adapter,) = result.adapter_results
    assert adapter.status == "resource_exceeded" and not adapter.markdown_path.exists()
    assert not (adapter.staging_dir / "scientific-quality.json").exists()


def test_supervised_deadline_reaps_worker(tmp_path):
    source, target = tmp_path / "source.pdf", tmp_path / "job"
    _fixture(source, 1, 8)
    with pytest.raises(ResourceExceeded, match="worker terminated"):
        run_scientific_worker(
            source, target, ExtractionOptions("omit_strict", "scientific"), 0.001
        )
    assert not (target / "scientific-quality.json").exists()


def test_discovery_receipt_cap_can_precede_page_cap(tmp_path):
    source = tmp_path / "dense.pdf"
    with fitz.open() as doc:
        for _ in range(3):
            page = doc.new_page()
            for i in range(16):
                page.insert_text((55, 40 + 20 * i), "x+1=2")
        doc.save(source)
    for discover in (False, True):
        options = ExtractionOptions(
            "omit_strict", "scientific", budget=ScientificBudget(pages=8, receipt_bytes=16_384),
            discover_math=discover,
        )
        result = run_full_tournament(source, tmp_path / "jobs", options=options)
        assert not result.winner and not result.promoted
        (adapter,) = result.adapter_results
        receipt = adapter.staging_dir / "scientific-quality.json"
        if discover:
            assert adapter.status == "resource_exceeded" and not receipt.exists()
            assert "receipt limit exceeded" in adapter.error_message
            assert not adapter.markdown_path.exists()
        else:
            assert adapter.status == "ok" and receipt.is_file()


def test_concurrent_scientific_jobs_have_independent_receipts(tmp_path):
    source = tmp_path / "source.pdf"
    _fixture(source, 3, 8)
    options = ExtractionOptions("omit_strict", "scientific")
    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(
                lambda _: run_full_tournament(
                    source, tmp_path / "jobs", options=options
                ),
                range(2),
            )
        )
    directories = {result.adapter_results[0].staging_dir for result in results}
    assert len(directories) == 2
    for location in directories:
        receipt = json.loads((location / "scientific-quality.json").read_bytes())
        assert receipt["statistics"]["region_count"] == len(receipt["regions"]) == 24
        assert not receipt["consumer_eligible"]


def test_shadowed_distribution_version_is_not_source_identity(tmp_path):
    original = Path(anydoc2md.__file__).resolve().parent
    shadow = tmp_path / "shadow"
    shutil.copytree(
        original, shadow / "anydoc2md", ignore=shutil.ignore_patterns("__pycache__")
    )
    dist = tmp_path / "installed" / "any_doc_to_md-9.9.dist-info"
    dist.mkdir(parents=True)
    (dist / "METADATA").write_text(
        "Name: any-doc-to-md\nVersion: 9.9\n", encoding="utf-8"
    )
    source = tmp_path / "source.pdf"
    _fixture(source, 1, 1)

    def invoke(label):
        root = tmp_path / label
        env = dict(
            os.environ, PYTHONPATH=os.pathsep.join((str(shadow), str(dist.parent)))
        )
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "anydoc2md",
                "convert",
                str(source),
                "-o",
                str(root),
                "--no-images",
                "--scientific",
            ],
            env=env,
            cwd=tmp_path,
            capture_output=True,
            check=False,
            timeout=15,
        )
        assert completed.returncode == 1, completed.stderr
        return json.loads((root / "scientific-quality.json").read_bytes())

    before = invoke("before")
    with (shadow / "anydoc2md" / "__init__.py").open("a", encoding="utf-8") as stream:
        stream.write("\nSLICE_C_SHADOW_WITNESS = True\n")
    after = invoke("after")
    assert before["adtm_version"] == after["adtm_version"] == "9.9"
    assert (
        before["executable_provenance"]["manifest_sha256"]
        != after["executable_provenance"]["manifest_sha256"]
    )
    assert after["executable_provenance"]["git_revision"] is None
