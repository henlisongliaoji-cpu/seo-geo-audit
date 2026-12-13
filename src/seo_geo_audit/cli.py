"""Command line interface: seo-geo-audit https://example.com"""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from . import PROJECT_URL, __version__
from .audit import run_audit
from .fetch import Fetcher
from .report import render_json, render_markdown, render_text


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="seo-geo-audit",
        description="SEO + AI-search (GEO) health check for websites, with extra checks for B2B export sites.",
        epilog=f"Docs: {PROJECT_URL}",
    )
    p.add_argument("url", help="website to audit, e.g. https://example.com")
    p.add_argument("-n", "--max-pages", type=int, default=25, help="pages to sample from the sitemap (default 25)")
    p.add_argument("-f", "--format", choices=["text", "md", "json"], default="text", help="output format")
    p.add_argument("-l", "--lang", choices=["en", "zh"], default="en", help="report language (en or zh)")
    p.add_argument("-o", "--output", help="write the report to this file instead of stdout")
    p.add_argument("--timeout", type=float, default=15.0, help="seconds per request (default 15)")
    p.add_argument("--delay", type=float, default=0.3, help="seconds between requests (default 0.3, be polite)")
    p.add_argument("--user-agent", help="override the User-Agent header")
    p.add_argument("--fail-under", type=int, metavar="SCORE",
                   help="exit with code 1 if the overall score is below SCORE (useful in CI)")
    p.add_argument("-q", "--quiet", action="store_true", help="no progress messages")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    ua = args.user_agent or f"Mozilla/5.0 (compatible; seo-geo-audit/{__version__}; +{PROJECT_URL})"
    fetcher = Fetcher(user_agent=ua, timeout=args.timeout, delay=args.delay)

    def progress(msg: str) -> None:
        if not args.quiet:
            print(f"  {msg}", file=sys.stderr, flush=True)

    try:
        result = run_audit(args.url, max_pages=max(1, args.max_pages), fetcher=fetcher, progress=progress)
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130

    if args.format == "json":
        report = render_json(result, args.lang)
    elif args.format == "md":
        report = render_markdown(result, args.lang)
    else:
        color = args.output is None and sys.stdout.isatty() and not os.environ.get("NO_COLOR")
        report = render_text(result, args.lang, color=color)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(report)
        progress(f"Report written to {args.output}")
    else:
        sys.stdout.write(report)

    if args.fail_under is not None and result.score < args.fail_under:
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
