"""Fingerprint Python source files on disk beneath the resolved package root."""

import hashlib
import json
import subprocess
from importlib import metadata
from pathlib import Path


def executable_provenance() -> dict:
    root = Path(__file__).resolve().parent
    entries = {}
    for source in sorted(root.rglob("*.py")):
        entries[source.relative_to(root).as_posix()] = hashlib.sha256(
            source.read_bytes()
        ).hexdigest()
    manifest = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()
    git_revision, dirty = _git(root)
    dependencies = {}
    for name in ("PyMuPDF", "markdown-it-py", "beautifulsoup4"):
        try:
            dependencies[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            dependencies[name] = None
    return {
        "contract": "adtm-executable-source-1",
        "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        "file_count": len(entries),
        "git_revision": git_revision,
        "dirty": dirty,
        "dependencies": dependencies,
    }


def _git(root: Path) -> tuple[str | None, bool | None]:
    # A vendored or installed package must not inherit the revision of an unrelated repo.
    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(root), *args],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        ).strip()

    try:
        git("ls-files", "--error-unmatch", "__init__.py")
        return git("rev-parse", "HEAD"), bool(
            git("status", "--porcelain", "--untracked-files=all", "--", ".")
        )
    except (OSError, subprocess.SubprocessError):
        return None, None
