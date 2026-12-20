"""Render audited Markdown into a standalone, local HTML article."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

from ..validation.contracts import web_url
from ..validation.files import EditorialError, contained_path, read_text

MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")


@dataclass(frozen=True)
class FigureLink:
    path: str
    alt: str


def _link(folder: Path, url: str, *, image: bool) -> str:
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc:
        if image:
            raise EditorialError("Article images must be local files")
        try:
            return web_url(url)
        except ValueError:
            raise EditorialError("Article link must use HTTP(S) or a local path") from None
    if not parsed.path and parsed.fragment and not image:
        return url
    relative = unquote(parsed.path, errors="strict")
    if not contained_path(folder, relative).is_file() or parsed.query:
        raise EditorialError("Article link must resolve to a local file")
    return relative


def render_article(folder: Path) -> tuple[bytes, list[FigureLink]]:
    text = read_text(folder / "article.md")
    if not text.strip():
        raise EditorialError("article.md is empty")
    tokens = MARKDOWN.parse(text)
    figures = []
    for token in tokens:
        for child in token.children or []:
            if child.type == "image":
                source = _link(folder, child.attrGet("src"), image=True)
                alt = MARKDOWN.renderer.renderInlineAsText(child.children or [], MARKDOWN.options, {})
                if not alt.strip():
                    raise EditorialError("Every article image needs alt text")
                figures.append(FigureLink(source, alt))
            elif child.type == "link_open":
                _link(folder, child.attrGet("href"), image=False)
    heading = next(
        (tokens[index + 1].content for index, token in enumerate(tokens)
         if token.type == "heading_open" and token.tag == "h1"),
        None,
    )
    if not heading:
        raise EditorialError("article.md must have a publication title")
    body = MARKDOWN.renderer.render(tokens, MARKDOWN.options, {})
    document = f"""<!doctype html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'">
<title>{escape(heading)}</title>
<style>
html{{color-scheme:light dark}}
body{{font:1.0625rem/1.65 system-ui,sans-serif;max-width:76ch;margin:2rem auto;padding:0 1rem}}
img{{display:block;max-width:100%;height:auto;margin:1.5rem 0}}
pre{{overflow:auto}} table{{border-collapse:collapse;display:block;overflow:auto}}
td,th{{border:1px solid #94A3B8;padding:.35rem .55rem}}
</style>
</head>
<body><main><article>
{body}</article></main></body>
</html>
"""
    return document.encode("utf-8"), figures
