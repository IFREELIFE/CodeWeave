# CodeWeave

**v6.0.0** · [中文](README.md) · [Skill catalog](INDEX.md) · [Changes](CHANGELOG.md) · [Releases](https://github.com/IFREELIFE/CodeWeave/releases)

Run `python skills/project-creation/scripts/scaffold.py --help` from the complete checkout. Choose one of seven starters and an empty directory outside the library. Read HANDOFF.md and use impact.json to plan retests after changes. See the [v6 evidence and limits](REVIEW-v6.md), [language drills](tests/stacks/README.md), [Rust desktop checks](tests/gui/README.md) and [service recovery exercises](tests/services/README.md).

CodeWeave adds 34 engineering skills to Codex. Use them to explore a repository, build a new project, resume work, trace changes and verify delivery. The main stacks are Java, Rust, Python, JavaScript, TypeScript, Vue and Kotlin. Most skill content is in Chinese.

## Get started on Windows

The [matched coding pilot](tests/comparison/README.md) used 24 sessions across eight short tasks. All three conditions passed all eight tasks. This sample cannot establish a gain in coding success.

Install Codex, Git 2.41+, Python 3.11+ and Node.js 22+. Choose a persistent local directory. Inspect the checkout before running its scripts.

```powershell
git clone https://github.com/IFREELIFE/CodeWeave.git
Set-Location CodeWeave
py -3 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --only-binary=:all: PyYAML==6.0.4
& $py -B -X utf8 scripts/install.py install
& $py -B -X utf8 scripts/install.py status
```

The installer checks the repository, links your profile's .agents/skills to the checkout and appends a marked section to the effective global Codex instructions. Existing unmanaged links and skills directories are protected. Use status alone for a manual installation. Append --home with a temporary profile path to test without changing the active profile. Optional Windows x64 tools require an explicit --with-tools and network access.

Start a new Codex session in another project. Try “Trace the order endpoint and list consumers of the inventory field. Keep the repository read-only.” Or “Create a Rust desktop import tool with progress, cancellation and retry. Test the boundary cases.”

## Check, upgrade and undo

Run scripts/doctor.py --portable and scripts/run-tests.py --portable with the same Python. CI uses these checks without a Codex login. Full local checks additionally need the [optional tools](vendor/TOOLS.md) and local integration. To switch a managed installation, clone a release into a second directory and run scripts/install.py switch there. Run switch from the previous checkout to roll back. Run scripts/install.py uninstall from the active checkout to detach it. It keeps source files and local environments. See [setup](docs/setup.md) for details.

Original work is available under [MIT](LICENSE). Third-party materials retain their own licenses in [vendor](vendor/).
