"""Example: use star-doctor as a library in your own script or CI job.

Run from the repo root:
    PYTHONPATH=src python examples/audit_in_ci.py owner/repo
"""

import sys

from star_doctor.sources import audit_github, audit_local, is_slug


def main(target: str) -> int:
    report = audit_github(target) if is_slug(target) else audit_local(target)
    print(f"{report.target}: {report.score}/100 (grade {report.grade})")
    for check in report.fixes[:3]:
        print(f"  fix next: {check.title} — {check.fix}")
    return 0 if report.score >= 80 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
