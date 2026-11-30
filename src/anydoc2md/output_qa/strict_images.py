"""Check rendered Markdown structure and a closed inventory of native output files."""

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
_IMAGE_PATH = re.compile(r"\.(?:png|jpe?g|gif|webp|svg|tiff?|bmp|avif|ico|jp2)$", re.I)
_IMAGE_DATA = re.compile(r"data\s*:\s*image\s*/", re.I)


def _asset_url(value: str) -> bool:
    value = unquote(value)
    return bool(_IMAGE_DATA.search(value) or _IMAGE_PATH.search(urlsplit(value).path))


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
        }:
            return True
        if tag.name == "input" and str(tag.get("type", "")).lower() == "image":
            return True
        if tag.name == "style" or tag.has_attr("style") or tag.has_attr("srcset"):
            return True
        if any(
            _asset_url(str(tag[attr]))
            for attr in ("src", "href", "background", "poster")
            if tag.has_attr(attr)
        ):
            return True
    return False


def validate_image_free(
    directory: Path, allowed: frozenset[str] = STRICT_FILES
) -> None:
    for path in directory.iterdir():
        if path.name not in allowed or path.is_symlink() or not path.is_file():
            raise ValueError(f"Unexpected artifact in strict output: {path.name}")
        if path.suffix == ".json":
            with path.open(encoding="utf-8") as stream:
                json.load(stream)
    markdown = directory / "index.md"
    if markdown.exists() and image_markup(markdown.read_text(encoding="utf-8")):
        raise ValueError("Active image or style markup in strict output")
