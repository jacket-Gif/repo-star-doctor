"""Render a Report as text, Markdown, or JSON."""

from __future__ import annotations

import json

from .audit import FAIL, PASS, UNKNOWN, WARN, Report

_ICON = {PASS: "✓", WARN: "!", FAIL: "✗", UNKNOWN: "?"}


def render_text(report: Report) -> str:
    lines = [
        f"star-doctor: {report.target}",
        f"Star-readiness score: {report.score}/100 (grade {report.grade})",
    ]
    if report.traction:
        t = report.traction
        lines.append(
            f"Traction so far: {t.get('stars')} stars, {t.get('forks')} forks, "
            f"{t.get('watchers')} watchers (not part of the score)"
        )
    lines.append("")
    for check in report.checks:
        lines.append(
            f"[{_ICON[check.status]}] {check.title} "
            f"({check.earned:g}/{check.weight}) — {check.detail}"
        )
    if report.fixes:
        lines += ["", "Fix these first (biggest score win first):"]
        for i, check in enumerate(report.fixes, 1):
            lines.append(f"{i}. {check.title}: {check.fix}")
    else:
        lines += ["", "Nothing to fix. Now go tell people it exists."]
    return "\n".join(lines) + "\n"


def render_markdown(report: Report) -> str:
    lines = [
        f"# star-doctor report: `{report.target}`",
        "",
        f"**Star-readiness score: {report.score}/100 (grade {report.grade})**",
        "",
    ]
    if report.traction:
        t = report.traction
        lines += [
            f"Traction so far: {t.get('stars')} stars, {t.get('forks')} forks, "
            f"{t.get('watchers')} watchers (reported, not scored).",
            "",
        ]
    lines += ["| Check | Points | Detail |", "| --- | --- | --- |"]
    for check in report.checks:
        detail = check.detail.replace("|", "\\|")
        lines.append(
            f"| {_ICON[check.status]} {check.title} "
            f"| {check.earned:g}/{check.weight} | {detail} |"
        )
    if report.fixes:
        lines += ["", "## Fix these first", ""]
        for i, check in enumerate(report.fixes, 1):
            lines.append(f"{i}. **{check.title}** — {check.fix}")
    else:
        lines += ["", "Nothing to fix. Now go tell people it exists."]
    return "\n".join(lines) + "\n"


def render_json(report: Report) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n"
