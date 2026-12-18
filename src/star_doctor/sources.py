"""Fetch audit inputs from GitHub's REST API or from a local directory."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from .audit import (
    Report,
    meta_checks,
    readme_checks,
    release_check,
    structure_checks,
)

API = "https://api.github.com"
_SLUG = re.compile(r"^[\w.-]+/[\w.-]+$")


class AuditError(RuntimeError):
    pass


def is_slug(target: str) -> bool:
    return bool(_SLUG.match(target)) and not Path(target).exists()


def _get(url: str, accept: str = "application/vnd.github+json") -> bytes | None:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": accept,
            "User-Agent": "star-doctor (https://github.com/jacket-Gif/repo-star-doctor)",
            **(
                {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"}
                if os.environ.get("GITHUB_TOKEN")
                else {}
            ),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        if exc.code in (403, 429):
            raise AuditError(
                "GitHub API rate limit hit. Set GITHUB_TOKEN to raise the "
                "limit, or wait and retry."
            ) from exc
        raise AuditError(f"GitHub API error {exc.code} for {url}") from exc
    except urllib.error.URLError as exc:
        raise AuditError(f"Network error reaching GitHub: {exc.reason}") from exc


def audit_github(slug: str) -> Report:
    raw = _get(f"{API}/repos/{slug}")
    if raw is None:
        raise AuditError(
            f"{slug} not found (or it is private — private repos cannot "
            "be starred by anyone else; make it public first)."
        )
    meta = json.loads(raw)

    readme_raw = _get(
        f"{API}/repos/{slug}/readme", accept="application/vnd.github.raw+json"
    )
    readme = readme_raw.decode("utf-8", "replace") if readme_raw else None

    names: set[str] = set()
    contents = _get(f"{API}/repos/{slug}/contents")
    if contents:
        for item in json.loads(contents):
            names.add(item["path"])
            if item["type"] == "dir" and item["name"] in (".github",):
                sub = _get(f"{API}/repos/{slug}/contents/.github")
                if sub:
                    for entry in json.loads(sub):
                        names.add(entry["path"])
                        if entry["name"] == "workflows":
                            wf = _get(
                                f"{API}/repos/{slug}/contents/.github/workflows"
                            )
                            if wf:
                                names.update(e["path"] for e in json.loads(wf))

    releases = _get(f"{API}/repos/{slug}/releases?per_page=1")
    has_release = bool(json.loads(releases)) if releases else None

    report = Report(target=slug)
    report.checks = (
        meta_checks(meta)
        + readme_checks(readme)
        + structure_checks(names)
        + [release_check(has_release)]
    )
    report.traction = {
        "stars": meta.get("stargazers_count"),
        "forks": meta.get("forks_count"),
        "watchers": meta.get("subscribers_count"),
        "open_issues": meta.get("open_issues_count"),
    }
    return report


_SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build"}


def audit_local(path: str) -> Report:
    root = Path(path)
    if not root.is_dir():
        raise AuditError(f"{path} is not a directory.")
    names: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        rel = Path(dirpath).relative_to(root)
        for name in filenames:
            names.add(str(rel / name) if str(rel) != "." else name)
        for name in dirnames:
            names.add(str(rel / name) if str(rel) != "." else name)

    readme = None
    for candidate in ("README.md", "README.rst", "README.txt", "README"):
        f = root / candidate
        if f.is_file():
            readme = f.read_text(encoding="utf-8", errors="replace")
            break

    license_name = None
    for candidate in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        f = root / candidate
        if f.is_file():
            head = f.read_text(encoding="utf-8", errors="replace")[:200]
            license_name = "MIT" if "MIT" in head else "present"
            break

    # Local mode cannot see description/topics/homepage; leave them out
    # (UNKNOWN) instead of penalising the score for invisible metadata.
    meta = {"license": {"spdx_id": license_name} if license_name else None}
    report = Report(target=str(root))
    report.checks = (
        meta_checks(meta) + readme_checks(readme) + structure_checks(names)
    )
    return report
