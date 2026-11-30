"""Check rendered Markdown structure and a closed inventory of native output files."""

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

STRICT_FILES = frozenset(
    {
        "index.md",
        "removed-blocks.json",
        "adapter_result.json",
        "scientific-quality.json",
        "omitted-visuals.json",
    }
)
_IMAGE_PATH = re.compile(
    r"\.(?:png|jpe?g|gif|webp|svgz?|tiff?|bmp|avif|ico|jp2|jxl|heic|heif|apng)$", re.I
)
_DATA = re.compile(r"\bdata\s*:", re.I)
_RESOURCE_ATTRS = {
    "src",
    "srcset",
    "background",
    "poster",
    "style",
    "xlink:href",
    "srcdoc",
    "ping",
}


def _asset_url(value: str) -> bool:
    value = unquote(value)
    url = urlsplit(value)
    return bool(
        _DATA.search(value)
        or _IMAGE_PATH.search(url.path)
        or url.scheme.lower() not in {"", "http", "https", "mailto"}
    )


def image_markup(markdown: str) -> bool:
    # Render Markdown so escaped examples, code and plain discussion are
    # distinguishable from active image or link syntax.
    from bs4 import BeautifulSoup
    from markdown_it import MarkdownIt

    parser = MarkdownIt("commonmark", {"html": True})
    # The generated HTML is inspected, never displayed or executed.
    parser.validateLink = lambda _url: True
    html = parser.render(markdown)
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(True):
        if tag.name in {
            "img",
            "picture",
            "image",
            "svg",
            "object",
            "embed",
            "iframe",
            "base",
            "script",
            "link",
            "video",
            "audio",
            "source",
            "track",
            "canvas",
            "math",
            "meta",
            "frame",
            "frameset",
            "applet",
        }:
            return True
        if tag.name == "input" and str(tag.get("type", "")).lower() == "image":
            return True
        if tag.name == "style" or any(
            attr in _RESOURCE_ATTRS or attr.startswith("on") for attr in tag.attrs
        ):
            return True
        if tag.has_attr("href") and (tag.name != "a" or _asset_url(str(tag["href"]))):
            return True
    return False


def validate_image_free(
    directory: Path, allowed: frozenset[str] = STRICT_FILES
) -> None:
    for path in directory.iterdir():
        if path.name not in allowed or path.is_symlink() or not path.is_file():
            raise ValueError(f"Unexpected artifact in strict output: {path.name}")
        if path.suffix == ".json":
            read_strict_sidecar(path)
    markdown = directory / "index.md"
    if markdown.exists() and image_markup(markdown.read_text(encoding="utf-8")):
        raise ValueError("Active image or style markup in strict output")


def read_strict_sidecar(path: Path, content: bytes | None = None):
    from anydoc2md.output_qa.strict_sidecars import (
        InvalidStrictSidecar,
        validate_sidecar,
    )

    try:
        data = json.loads(
            path.read_bytes() if content is None else content,
            object_pairs_hook=_unique_object,
        )
    except (ValueError, RecursionError) as exc:
        raise InvalidStrictSidecar(
            f"Invalid strict sidecar: {path.name}: invalid JSON"
        ) from exc
    validate_sidecar(path.name, data)
    return data


def _unique_object(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate field in strict sidecar")
        result[key] = value
    return result


def inventory(directory: Path) -> dict[str, str]:
    result = {}
    for path in directory.iterdir():
        if path.is_symlink() or not path.is_file():
            raise ValueError("Strict output inventory contains a non-regular file")
        with path.open("rb") as stream:
            result[path.name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result
