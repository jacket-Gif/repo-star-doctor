"""Core audit logic for star-doctor.

The score measures *star readiness*: the things a repo owner controls
(description, README, demo, license, CI, tests...). It deliberately does
not reward existing stars — popularity is reported separately as
"traction", because scoring a new repo down for having no stars yet
would be circular.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

PASS, WARN, FAIL, UNKNOWN = "pass", "warn", "fail", "unknown"


@dataclass
class Check:
    id: str
    title: str
    weight: int
    status: str
    detail: str
    fix: str = ""

    @property
    def earned(self) -> float:
        if self.status == PASS:
            return float(self.weight)
        if self.status == WARN:
            return self.weight / 2
        return 0.0


@dataclass
class Report:
    target: str
    checks: list[Check] = field(default_factory=list)
    traction: dict = field(default_factory=dict)

    @property
    def score(self) -> int:
        applicable = sum(c.weight for c in self.checks if c.status != UNKNOWN)
        if applicable == 0:
            return 0
        earned = sum(c.earned for c in self.checks if c.status != UNKNOWN)
        return round(earned / applicable * 100)

    @property
    def grade(self) -> str:
        s = self.score
        for cutoff, grade in [(90, "A"), (80, "B"), (65, "C"), (50, "D")]:
            if s >= cutoff:
                return grade
        return "F"

    @property
    def fixes(self) -> list[Check]:
        """Failed/warned checks, biggest score win first."""
        todo = [c for c in self.checks if c.status in (FAIL, WARN)]
        return sorted(todo, key=lambda c: c.weight - c.earned, reverse=True)

    def to_dict(self) -> dict:
        return {
            "target": self.target,
            "score": self.score,
            "grade": self.grade,
            "traction": self.traction,
            "checks": [asdict(c) for c in self.checks],
            "fixes": [c.id for c in self.fixes],
        }


# ---------------------------------------------------------------- README --

_INSTALL = re.compile(
    r"(install|installation|getting started|quick ?start|setup|"
    r"安装|快速开始|上手|部署)",
    re.IGNORECASE,
)
_USAGE = re.compile(
    r"(usage|example|how to use|tutorial|demo|"
    r"用法|使用|示例|例子|教程|演示)",
    re.IGNORECASE,
)
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]+\)|<img\s", re.IGNORECASE)
_BADGE = re.compile(r"img\.shields\.io|badge", re.IGNORECASE)


def _headings(readme: str) -> str:
    return "\n".join(
        line for line in readme.splitlines() if line.lstrip().startswith("#")
    )


def readme_checks(readme: str | None) -> list[Check]:
    if not readme:
        return [
            Check(
                "readme", "README exists", 10, FAIL,
                "No README found. This is the landing page of the repo; "
                "without one almost nobody stars.",
                "Add a README.md: what it does, who it is for, one screenshot "
                "or demo, install command, one usage example.",
            )
        ]
    headings = _headings(readme)
    checks = [
        Check("readme", "README exists", 10, PASS,
              f"README found ({len(readme)} characters)."),
        Check(
            "readme_length", "README is substantial", 6,
            PASS if len(readme) >= 1500 else WARN if len(readme) >= 500 else FAIL,
            f"README is {len(readme)} characters "
            "(aim for 1500+: problem, install, usage, FAQ).",
            "Expand the README: the problem it solves, install, usage "
            "examples, configuration, FAQ.",
        ),
        Check(
            "readme_install", "Install / quickstart section", 8,
            PASS if _INSTALL.search(headings) else FAIL,
            "Found an install/quickstart heading."
            if _INSTALL.search(headings)
            else "No install/quickstart heading in the README.",
            "Add a '## Install' or '## Quick start' section with a copy-paste "
            "command. Friction here kills stars.",
        ),
        Check(
            "readme_usage", "Usage / example section", 8,
            PASS if _USAGE.search(headings) else FAIL,
            "Found a usage/example heading."
            if _USAGE.search(headings)
            else "No usage/example heading in the README.",
            "Add a '## Usage' section showing the smallest useful example "
            "and its output.",
        ),
        Check(
            "readme_demo", "Screenshot, GIF or demo in README", 6,
            PASS if _IMAGE.search(readme) else FAIL,
            "README contains an image."
            if _IMAGE.search(readme)
            else "README has no image. People star what they can see working.",
            "Add a screenshot, terminal GIF, or architecture diagram near "
            "the top of the README.",
        ),
        Check(
            "readme_badges", "Status badges", 2,
            PASS if _BADGE.search(readme) else WARN,
            "Badges found." if _BADGE.search(readme)
            else "No badges. Minor, but CI/license badges signal a "
                 "maintained project.",
            "Add CI and license badges (shields.io) under the title.",
        ),
    ]
    return checks


# ------------------------------------------------------------- repo meta --

def _days_since(iso: str | None) -> int | None:
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (datetime.now(timezone.utc) - dt).days


def meta_checks(meta: dict) -> list[Check]:
    """Checks from GitHub repo metadata. Missing keys -> UNKNOWN."""
    checks: list[Check] = []

    def add(check: Check) -> None:
        checks.append(check)

    if "description" in meta:
        desc = (meta.get("description") or "").strip()
        add(Check(
            "description", "Repo description", 8,
            PASS if len(desc) >= 20 else WARN if desc else FAIL,
            f"Description: {desc!r}" if desc else "No description. "
            "Search results and link previews show a blank line.",
            "Write a one-line description: what it does + who it is for. "
            "This line is what people read before clicking.",
        ))
    if "topics" in meta:
        topics = meta.get("topics") or []
        add(Check(
            "topics", "Topics (discoverability)", 6,
            PASS if len(topics) >= 3 else WARN if topics else FAIL,
            f"{len(topics)} topic(s): {', '.join(topics) or 'none'}.",
            "Add 3-8 topics (language, domain, use case). Topics are how "
            "strangers find the repo on GitHub.",
        ))
    if "homepage" in meta:
        home = (meta.get("homepage") or "").strip()
        add(Check(
            "homepage", "Homepage / live demo link", 6,
            PASS if home else FAIL,
            f"Homepage: {home}" if home else "No homepage/demo link.",
            "Link a live demo, docs site, or the README's demo section. "
            "A clickable demo converts visitors to stars.",
        ))
    if "license" in meta:
        lic = meta.get("license")
        name = (lic or {}).get("spdx_id") if isinstance(lic, dict) else lic
        add(Check(
            "license", "License", 8,
            PASS if name and name != "NOASSERTION" else FAIL,
            f"License: {name}" if name else "No license detected. "
            "Without one, others legally cannot reuse the code.",
            "Add an MIT (or Apache-2.0) LICENSE file. No license is a "
            "silent star-killer for anything meant to be reused.",
        ))
    if "pushed_at" in meta:
        days = _days_since(meta.get("pushed_at"))
        add(Check(
            "activity", "Recent activity", 6,
            UNKNOWN if days is None else
            PASS if days <= 90 else WARN if days <= 365 else FAIL,
            f"Last push {days} day(s) ago." if days is not None
            else "Push date unknown.",
            "Ship something small and visible. A repo untouched for a "
            "year reads as abandoned, however good the code is.",
        ))
    if "has_issues" in meta:
        add(Check(
            "issues", "Issues enabled", 2,
            PASS if meta.get("has_issues") else WARN,
            "Issues are enabled." if meta.get("has_issues")
            else "Issues are disabled; feedback has nowhere to go.",
            "Enable Issues so users can report bugs and request features.",
        ))
    if "archived" in meta and meta.get("archived"):
        add(Check(
            "archived", "Not archived", 10, FAIL,
            "The repo is archived (read-only).",
            "Unarchive it if the project is alive again.",
        ))
    if "private" in meta and meta.get("private"):
        add(Check(
            "visibility", "Public visibility", 10, FAIL,
            "The repo is private. Nobody outside the collaborators can "
            "see it, let alone star it.",
            "Make the repo public (after checking for secrets) — stars "
            "only exist on public repos.",
        ))
    return checks


def structure_checks(names: set[str], *, known: bool = True) -> list[Check]:
    """Checks from a set of paths (root listing or local walk)."""
    if not known:
        return []
    lower = {n.lower() for n in names}
    roots = {n.split("/")[0].lower() for n in names}

    def has(*candidates: str) -> bool:
        return any(c in lower or c in roots for c in candidates)

    has_ci = any(
        n.startswith(".github/workflows/") for n in lower
    ) or has(".gitlab-ci.yml", ".travis.yml", "azure-pipelines.yml")
    has_tests = has("tests", "test", "spec", "__tests__") or any(
        re.search(r"(^|/)(test_[^/]+|[^/]+_test)\.", n) for n in lower
    )
    return [
        Check(
            "ci", "CI workflow", 6,
            PASS if has_ci else FAIL,
            "CI workflow found." if has_ci else "No CI workflow found.",
            "Add a GitHub Actions workflow that runs the tests on push. "
            "A green badge is proof the project works.",
        ),
        Check(
            "tests", "Tests present", 6,
            PASS if has_tests else FAIL,
            "Tests found." if has_tests else "No tests found.",
            "Add at least a smoke test suite and run it in CI. "
            "'It works on my machine' does not earn stars.",
        ),
        Check(
            "examples", "Examples directory", 4,
            PASS if has("examples", "example", "demo", "samples") else WARN,
            "Examples found." if has("examples", "example", "demo", "samples")
            else "No examples/ directory.",
            "Add examples/ with one runnable, copy-pasteable example.",
        ),
        Check(
            "contributing", "CONTRIBUTING guide", 3,
            PASS if has("contributing.md", ".github/contributing.md") else WARN,
            "CONTRIBUTING found."
            if has("contributing.md", ".github/contributing.md")
            else "No CONTRIBUTING guide.",
            "Add a short CONTRIBUTING.md: how to run tests, how to send a PR.",
        ),
    ]


def release_check(has_release: bool | None) -> Check:
    if has_release is None:
        return Check("releases", "Tagged release", 4, UNKNOWN,
                     "Release information unavailable.")
    return Check(
        "releases", "Tagged release", 4,
        PASS if has_release else WARN,
        "At least one release is published." if has_release
        else "No releases yet.",
        "Tag a v0.1.0 release with notes. Releases give people a reason "
        "to watch/star and a version to pin.",
    )
