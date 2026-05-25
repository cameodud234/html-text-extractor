#!/usr/bin/env python3
"""Fetch or read HTML and print its readable text."""

from __future__ import annotations

import argparse
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BLOCK_TAGS = {
    "address",
    "article",
    "aside",
    "blockquote",
    "br",
    "dd",
    "details",
    "dialog",
    "div",
    "dl",
    "dt",
    "fieldset",
    "figcaption",
    "figure",
    "footer",
    "form",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hr",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "pre",
    "section",
    "summary",
    "table",
    "td",
    "th",
    "tr",
    "ul",
}

SKIP_TAGS = {
    "canvas",
    "head",
    "iframe",
    "noscript",
    "script",
    "style",
    "svg",
    "template",
}


class TextExtractor(HTMLParser):
    """Small HTML-to-text parser tuned for LLM ingestion."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in SKIP_TAGS:
            self._skip_depth += 1
            return

        if self._skip_depth:
            return

        if tag in BLOCK_TAGS:
            self._append_break()

        if tag == "img":
            alt = self._attr(attrs, "alt")
            if alt:
                self._parts.append(f" [Image: {alt}] ")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
            return

        if not self._skip_depth and tag in BLOCK_TAGS:
            self._append_break()

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return

        text = data.strip()
        if text:
            self._parts.append(f"{text} ")

    def handle_entityref(self, name: str) -> None:
        if not self._skip_depth:
            self._parts.append(html.unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        if not self._skip_depth:
            self._parts.append(html.unescape(f"&#{name};"))

    def text(self) -> str:
        raw = "".join(self._parts)
        lines = [normalize_line(line) for line in raw.split("\n")]
        compact = "\n".join(lines)
        return re.sub(r"\n{3,}", "\n\n", compact).strip()

    def _append_break(self) -> None:
        if self._parts and not self._parts[-1].endswith("\n"):
            self._parts.append("\n\n")

    @staticmethod
    def _attr(attrs: Iterable[tuple[str, str | None]], name: str) -> str | None:
        for attr_name, value in attrs:
            if attr_name.lower() == name:
                return value
        return None


def normalize_line(line: str) -> str:
    line = re.sub(r"[ \t\r\f\v]+", " ", line)
    line = re.sub(r"\s+([,.;:!?%)\]}])", r"\1", line)
    line = re.sub(r"([(\\[{])\s+", r"\1", line)
    return line.strip()


def html_to_text(markup: str) -> str:
    parser = TextExtractor()
    parser.feed(markup)
    parser.close()
    return parser.text()


def fetch_html(url: str, timeout: float) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (compatible; html-text-extractor/1.0; "
                "+https://example.com/bot)"
            ),
            "Accept": "text/html,application/xhtml+xml",
        },
    )

    with urlopen(request, timeout=timeout) as response:
        content_type = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(content_type, errors="replace")


def read_html_source(source: str, timeout: float) -> str:
    if source == "-":
        return sys.stdin.read()

    path = Path(source)
    if path.exists():
        return path.read_text(encoding="utf-8", errors="replace")

    return fetch_html(source, timeout)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch or read HTML and output cleaned page text for LLM input."
    )
    parser.add_argument(
        "source",
        help=(
            "URL to fetch, local HTML file to read, or '-' to read raw HTML from stdin"
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="request timeout in seconds (default: 20)",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=0,
        help="truncate output to this many characters; 0 means no limit",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        markup = read_html_source(args.source, args.timeout)
        text = html_to_text(markup)
    except HTTPError as error:
        print(
            f"HTTP error fetching {args.source}: {error.code} {error.reason}",
            file=sys.stderr,
        )
        return 1
    except URLError as error:
        print(f"URL error fetching {args.source}: {error.reason}", file=sys.stderr)
        return 1
    except TimeoutError:
        print(f"Timed out fetching {args.source}", file=sys.stderr)
        return 1

    if args.max_chars > 0:
        text = text[: args.max_chars].rstrip()

    if not text:
        print(
            "No visible text found. The HTML may be mostly scripts, a bot challenge, "
            "or content rendered later by JavaScript.",
            file=sys.stderr,
        )

    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
