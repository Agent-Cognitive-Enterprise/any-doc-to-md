"""Paragraph-repair fingerprints must describe the bytes on disk on every OS.

Windows text-mode I/O writes `\\r\\n` and reads it back as `\\n`. Fingerprints
computed from Python strings then disagree with the files, every candidate is
untrusted, and repair silently never publishes. These tests pin byte-level
agreement with platform-independent inputs, so they fail on Linux too.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from anydoc2md.paragraph_repair.application import (
    apply_paragraph_continuity_repair,
    paragraph_repair_candidate_is_current,
)

from tests.test_paragraph_repair_staging_application import _row_sliced_fixture


def _row_sliced(newline: str) -> bytes:
    return _row_sliced_fixture().replace("\n", newline).encode("utf-8")


def _apply(tmp_path: Path, raw: bytes) -> Path:
    adapter_dir = tmp_path / "staging" / "inhouse"
    adapter_dir.mkdir(parents=True)
    (adapter_dir / "index.md").write_bytes(raw)
    source = tmp_path / "source.txt"
    source.write_bytes(b"source content")
    report = apply_paragraph_continuity_repair("inhouse", adapter_dir, source)
    assert report.accepted is True, report.reason
    return adapter_dir


def _sidecar(adapter_dir: Path) -> dict:
    return json.loads((adapter_dir / "paragraph_repair_report.json").read_bytes())


def test_crlf_adapter_output_yields_a_trusted_candidate(tmp_path: Path) -> None:
    """A Windows adapter writes CRLF `index.md`; repair must still be trusted."""
    raw = _row_sliced("\r\n")
    adapter_dir = _apply(tmp_path, raw)

    recorded = _sidecar(adapter_dir)["input"]
    assert recorded["sha256"] == hashlib.sha256(raw).hexdigest()
    assert recorded["size_bytes"] == len(raw)
    assert paragraph_repair_candidate_is_current(adapter_dir) is True


def test_repaired_output_bytes_match_the_recorded_fingerprint(tmp_path: Path) -> None:
    adapter_dir = _apply(tmp_path, _row_sliced("\n"))

    on_disk = (adapter_dir / "index_paragraph_repaired.md").read_bytes()
    recorded = _sidecar(adapter_dir)["output"]
    assert b"\r" not in on_disk
    assert recorded["sha256"] == hashlib.sha256(on_disk).hexdigest()
    assert recorded["size_bytes"] == len(on_disk)
    assert paragraph_repair_candidate_is_current(adapter_dir) is True


def test_crlf_and_lf_inputs_repair_to_identical_output(tmp_path: Path) -> None:
    """Line endings must not change what repair decides or publishes."""
    lf = _apply(tmp_path / "lf", _row_sliced("\n"))
    crlf = _apply(tmp_path / "crlf", _row_sliced("\r\n"))

    name = "index_paragraph_repaired.md"
    assert (lf / name).read_bytes() == (crlf / name).read_bytes()
    assert _sidecar(lf)["report"] == _sidecar(crlf)["report"]


def test_changed_crlf_input_is_still_untrusted(tmp_path: Path) -> None:
    adapter_dir = _apply(tmp_path, _row_sliced("\r\n"))
    (adapter_dir / "index.md").write_bytes(_row_sliced("\n"))

    assert paragraph_repair_candidate_is_current(adapter_dir) is False


def test_lone_cr_input_repairs_like_lf(tmp_path: Path) -> None:
    """Classic-Mac `\r` endings normalise exactly as universal newlines did."""
    lf = _apply(tmp_path / "lf", _row_sliced("\n"))
    cr = _apply(tmp_path / "cr", _row_sliced("\r"))

    name = "index_paragraph_repaired.md"
    assert (lf / name).read_bytes() == (cr / name).read_bytes()
    assert paragraph_repair_candidate_is_current(cr) is True


def test_fix_extensions_restore_crlf_index_byte_for_byte(tmp_path: Path) -> None:
    """A fix run must not rewrite `index.md` line endings and stale its fingerprint."""
    from anydoc2md.fix_application import apply_fix_extensions

    raw = _row_sliced("\r\n")
    adapter_dir = _apply(tmp_path, raw)
    staging_root = adapter_dir.parent
    (staging_root / "fix_extension.py").write_text(
        "def apply_fix_extension(src, staging, conv):\n"
        "    md = staging / 'index.md'\n"
        "    md.write_text(md.read_text(encoding='utf-8') + 'x', encoding='utf-8')\n",
        encoding="utf-8",
    )

    apply_fix_extensions("inhouse", adapter_dir, staging_root, tmp_path / "source.txt")

    assert (adapter_dir / "index.md").read_bytes() == raw
    assert paragraph_repair_candidate_is_current(adapter_dir) is True
