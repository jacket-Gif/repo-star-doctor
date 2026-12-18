import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from star_doctor.audit import (  # noqa: E402
    FAIL,
    PASS,
    WARN,
    Report,
    meta_checks,
    readme_checks,
    structure_checks,
)
from star_doctor.sources import audit_local, is_slug  # noqa: E402

GOOD_README = """# demo

![screenshot](docs/demo.png)
![CI](https://img.shields.io/badge/ci-passing-green)

## Install

pip install demo

## Usage

demo run

""" + ("More detail about the project and why it exists. " * 40)


def by_id(checks):
    return {c.id: c for c in checks}


def test_good_readme_passes_everything():
    checks = by_id(readme_checks(GOOD_README))
    assert all(c.status == PASS for c in checks.values())


def test_missing_readme_is_a_single_big_failure():
    checks = readme_checks(None)
    assert len(checks) == 1
    assert checks[0].status == FAIL and checks[0].weight == 10


def test_chinese_headings_count():
    readme = "# 项目\n\n## 安装\n\npip install x\n\n## 使用方法\n\nx run\n"
    checks = by_id(readme_checks(readme))
    assert checks["readme_install"].status == PASS
    assert checks["readme_usage"].status == PASS
    assert checks["readme_demo"].status == FAIL


def test_private_repo_is_flagged():
    checks = by_id(meta_checks({"private": True}))
    assert checks["visibility"].status == FAIL


def test_empty_metadata_fails_the_basics():
    checks = by_id(meta_checks({
        "description": "", "topics": [], "homepage": "",
        "license": None, "has_issues": True,
    }))
    assert checks["description"].status == FAIL
    assert checks["topics"].status == FAIL
    assert checks["license"].status == FAIL
    assert checks["issues"].status == PASS


def test_structure_checks():
    names = {".github/workflows/ci.yml", "tests/test_x.py",
             "examples/demo.py", "CONTRIBUTING.md", "README.md"}
    checks = by_id(structure_checks(names))
    assert all(c.status == PASS for c in checks.values())
    empty = by_id(structure_checks({"main.py"}))
    assert empty["ci"].status == FAIL
    assert empty["examples"].status == WARN


def test_score_excludes_unknown_and_warn_is_half():
    report = Report(target="x")
    report.checks = readme_checks(GOOD_README) + structure_checks({"main.py"})
    assert 0 < report.score < 100
    assert report.fixes[0].weight >= report.fixes[-1].weight


def test_local_audit(tmp_path):
    (tmp_path / "README.md").write_text(GOOD_README, encoding="utf-8")
    (tmp_path / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_demo.py").write_text("def test_ok():\n    assert True\n")
    report = audit_local(str(tmp_path))
    checks = by_id(report.checks)
    assert checks["license"].status == PASS
    assert checks["tests"].status == PASS
    assert "description" not in checks  # invisible locally, not penalised


def test_is_slug(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert is_slug("jacket-Gif/repo-star-doctor")
    assert not is_slug("./some/dir")
    assert not is_slug("just-a-name")
