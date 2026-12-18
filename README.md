# star-doctor ⭐🩺

[![CI](https://github.com/jacket-Gif/repo-star-doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/jacket-Gif/repo-star-doctor/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

**Why is nobody starring your repo?** star-doctor audits a GitHub repository
for *star-readiness* — the things you actually control — and hands you a
prioritised fix list, biggest score win first.

![star-doctor auditing a repository](docs/demo.svg)

Zero dependencies. No token required. Works on any public repo, or on a
local directory before you push.

## Quick start

```bash
git clone https://github.com/jacket-Gif/repo-star-doctor.git
cd repo-star-doctor
PYTHONPATH=src python -m star_doctor owner/repo     # any public repo
PYTHONPATH=src python -m star_doctor ./my-project   # local, pre-push
```

Or install it:

```bash
pip install .
star-doctor owner/repo
```

## Usage

```bash
star-doctor owner/repo                    # human-readable report
star-doctor owner/repo --format md        # Markdown, paste into an issue
star-doctor owner/repo --format json      # machine-readable
star-doctor . --fail-under 80             # CI gate: exit 1 below 80
```

Example — the most famous first repo on GitHub scores 27/100 on readiness
despite its 4,085 stars, which is exactly the point: stars measure fame,
this measures what you can fix today.

```text
$ star-doctor octocat/Hello-World
star-doctor: octocat/Hello-World
Star-readiness score: 27/100 (grade F)
Traction so far: 4085 stars, 8102 forks, 1762 watchers (not part of the score)

[✓] Repo description (8/8) — Description: 'My first repository on GitHub!'
[✗] Topics (discoverability) (0/6) — 0 topic(s): none.
[✗] License (0/8) — No license detected. Without one, others legally
    cannot reuse the code.
[✗] Install / quickstart section (0/8) — No install/quickstart heading
    in the README.
...

Fix these first (biggest score win first):
1. License: Add an MIT (or Apache-2.0) LICENSE file. ...
2. Install / quickstart section: Add a '## Install' section with a
   copy-paste command. Friction here kills stars.
```

A full sample report lives in [examples/sample-report.md](examples/sample-report.md).

## What it checks

| Area | Checks |
| --- | --- |
| Discoverability | description, topics, homepage/demo link |
| README | exists, substantial, install section, usage section, screenshot/demo, badges |
| Trust | license, CI workflow, tests, recent activity, tagged release |
| Community | issues enabled, examples, CONTRIBUTING |
| Visibility | private/archived repos are flagged — nobody can star what they cannot see |

English and Chinese README headings are both recognised
(`## Install` / `## 安装`, `## Usage` / `## 使用方法`).

## How the score works

The score is weighted by what converts a visitor into a stargazer:
README and license first, badges last. Existing stars are reported as
*traction* but never scored — marking a new repo down for having no stars
yet would be circular. Checks that cannot be observed (e.g. topics in
local mode) are excluded rather than counted against you.

Optional: set `GITHUB_TOKEN` to raise the GitHub API rate limit.

## FAQ

**Will this get me stars?** It removes the reasons people *don't* star:
no license, no demo, no install instructions, a private repo. You still
need something useful and a place where people can find it.

**Why not just buy stars?** Fake stars violate GitHub's terms and can get
the account flagged or banned. One real user is worth more than a hundred
bots.

## 中文说明

star-doctor 检查你的 GitHub 仓库「为什么没人 Star」：描述、话题、演示链接、
README 是否有安装/用法/截图、许可证、CI、测试、最近活跃度等，给出 0–100
的就绪度分数和按收益排序的修复清单。零依赖，不需要 token；可以查任何公开
仓库，也可以在推送前查本地目录。已有的 Star 数只作展示、不计入分数——新仓
库不该因为还没 Star 就被扣分。

```bash
PYTHONPATH=src python -m star_doctor 你的用户名/仓库名
```

## License

[MIT](LICENSE)
