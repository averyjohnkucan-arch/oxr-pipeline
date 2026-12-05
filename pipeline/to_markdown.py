#!/usr/bin/env python3
"""Convert a local PDF or image and export its figures alongside the Markdown."""

import argparse
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import quote

import httpx
from markdown_it import MarkdownIt

# Only the API's generated figure references are fetched. Other document links
# may point to external sites or may have been transcribed from the source.
FIGURE = re.compile(
    r"(?P<code>(?<!`)(?P<ticks>`+)(?!`)(?s:.*?)(?<!`)(?P=ticks)(?!`))"
    r"""|(?P<prefix>!\[[^\]\n]*\]\(|<img\b[^>\n]*?\bsrc=["'])(?P<path>/v1/images/(?P<digest>[0-9a-f]{64})\.png)(?=[)"'])""",
    re.IGNORECASE,
)


def write_atomic(target, data):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        staged = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.close()
            os.replace(staged, target)
        finally:
            staged.unlink(missing_ok=True)


def export_figures(markdown, client, base, output):
    """Make API figure URLs usable from an independent Markdown directory."""
    references = {}

    def replace(match):
        if match["code"] is not None:
            return match[0]
        path, expected = match["path"], match["digest"]
        url = base + path
        if output is None:
            return match["prefix"] + url
        if path not in references:
            directory = output.with_name(output.stem + ".assets")
            target = directory / (expected + ".png")
            if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
                response = client.get(url)
                response.raise_for_status()
                data = response.content
                if not data.startswith(b"\x89PNG\r\n\x1a\n") or hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError("OXR returned a figure that differs from the referenced PNG")
                write_atomic(target, data)
            references[path] = quote(directory.name, safe="") + "/" + target.name
        return match["prefix"] + references[path]

    if "/v1/images/" not in markdown.lower():
        return markdown
    # CommonMark maps these tokens to half-open source line ranges, including
    # nested list/quote contents. Editing the original text preserves formatting.
    lines = re.split(r"(?<=\n)|(?<=\r)(?!\n)", markdown)
    parts = []
    previous_end = 0
    for token in MarkdownIt("commonmark").parse(markdown):
        if token.type not in {"inline", "html_block"}:
            continue
        if token.type == "inline" and not any(child.type in {"image", "html_inline"} for child in token.children):
            continue
        start, end = token.map
        parts.append("".join(lines[previous_end:start]))
        parts.append(FIGURE.sub(replace, "".join(lines[start:end])))
        previous_end = end
    parts.extend(lines[previous_end:])
    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--image-format", choices=("url", "base64", "none"),
                        help="Export linked PNG files, inline PNG data, or omit figures. "
                             "Defaults to linked files with -o and inline data on stdout.")
    args = parser.parse_args()
    if args.output and args.output.resolve() == args.input.resolve():
        parser.error("The output path must differ from the source document")
    mode = args.image_format or ("url" if args.output else "base64")
    base = args.url.rstrip("/")
    with httpx.Client(timeout=httpx.Timeout(900, connect=20), trust_env=False) as client:
        with args.input.open("rb") as source:
            response = client.post(
                base + "/v1/parse/sync",
                files={"file": (args.input.name, source, mimetypes.guess_type(args.input.name)[0] or "application/octet-stream")},
                data={"api_key": "dummy", "output_formats": "markdown", "element_formats": json.dumps({"image": mode})},
            )
        response.raise_for_status()
        result = response.json()
        if result.get("code") != 0 or result.get("data", {}).get("error"):
            raise ValueError(result.get("message", "OXR returned a processing error"))
        content = result["data"]["result"]
        if content["file_name"] != args.input.name or not isinstance(content["outputs"].get("markdown"), str):
            raise ValueError("Unmatched OXR response")
        text = content["outputs"]["markdown"]
        if mode == "url":
            text = export_figures(text, client, base, args.output)
    if args.output:
        write_atomic(args.output, text.encode("utf-8"))
    else:
        print(text)


if __name__ == "__main__":
    main()
