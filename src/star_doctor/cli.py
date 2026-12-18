"""Command-line entry point: `star-doctor owner/repo` or `star-doctor ./path`."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .report import render_json, render_markdown, render_text
from .sources import AuditError, audit_github, audit_local, is_slug

_RENDERERS = {"text": render_text, "md": render_markdown, "json": render_json}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="star-doctor",
        description="Audit a GitHub repo for star-readiness and get a "
        "prioritised fix list. No dependencies; no token required.",
    )
    parser.add_argument(
        "target",
        help="GitHub repo as owner/repo, or a local directory path",
    )
    parser.add_argument(
        "--format", choices=sorted(_RENDERERS), default="text",
        help="output format (default: text)",
    )
    parser.add_argument(
        "--fail-under", type=int, metavar="N",
        help="exit 1 if the score is below N (for CI gates)",
    )
    parser.add_argument("--version", action="version",
                        version=f"star-doctor {__version__}")
    args = parser.parse_args(argv)

    try:
        report = (
            audit_github(args.target)
            if is_slug(args.target)
            else audit_local(args.target)
        )
    except AuditError as exc:
        print(f"star-doctor: {exc}", file=sys.stderr)
        return 2

    sys.stdout.write(_RENDERERS[args.format](report))
    if args.fail_under is not None and report.score < args.fail_under:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
