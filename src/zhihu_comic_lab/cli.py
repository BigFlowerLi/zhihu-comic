from __future__ import annotations

import argparse
from pathlib import Path

from .document import DocumentError, parse_document_path
from .exporters import write_html, write_json
from .fetcher import FetchError, fetch_article_url
from .storyboard import create_storyboard
from .styles import STYLE_PRESETS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zcomic",
        description="Create a comic storyboard from an authorized Chinese article.",
    )
    parser.add_argument("input", nargs="?", type=Path, help="Markdown or plain-text article path.")
    parser.add_argument("--url", help="Fetch article text from a public URL.")
    parser.add_argument("--title", help="Override article title.")
    parser.add_argument("--author", help="Source author name.")
    parser.add_argument(
        "--style",
        default="zhihu-clean",
        choices=sorted(STYLE_PRESETS),
        help="Comic style preset.",
    )
    parser.add_argument(
        "--panels",
        type=int,
        default=6,
        help="Number of panels to create, from 4 to 12.",
    )
    parser.add_argument(
        "--authorized",
        action="store_true",
        help="Confirm you own or are authorized to adapt the source text.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist"),
        help="Directory for storyboard outputs.",
    )
    parser.add_argument(
        "--basename",
        default="storyboard",
        help="Output file basename without extension.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if bool(args.input) == bool(args.url):
        parser.error("Provide exactly one source: an input file or --url.")

    fetched_title = None
    fetched_author = None
    if args.url:
        try:
            fetched = fetch_article_url(args.url)
        except FetchError as exc:
            parser.error(
                f"Could not fetch URL: {exc}. If the page requires login, export or paste the text into a local file."
            )
        text = fetched.text
        fetched_title = fetched.title
        fetched_author = fetched.author
    else:
        if not args.input.exists():
            parser.error(f"Input file not found: {args.input}")
        try:
            parsed = parse_document_path(args.input)
        except DocumentError as exc:
            parser.error(str(exc))
        text = parsed.text

    storyboard = create_storyboard(
        text,
        title=args.title or fetched_title,
        source_author=args.author or fetched_author or "Unknown",
        style=args.style,
        panel_count=args.panels,
        authorized=args.authorized,
    )

    json_path = args.output_dir / f"{args.basename}.json"
    html_path = args.output_dir / f"{args.basename}.html"
    write_json(storyboard, json_path)
    write_html(storyboard, html_path)

    print(f"Created {json_path}")
    print(f"Created {html_path}")
    if not args.authorized:
        print("Warning: source authorization is not confirmed. Review rights before publishing.")
    return 0
