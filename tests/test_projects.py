"""Local contracts for project intake, creation preflight and planning."""
import json
import os
from pathlib import Path
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

from doctor import ROOT, project_check
import releases
from route import suggest

READ, NEW, PLAN = "project-intelligence", "project-creation", "project-planning"
REF = "reference-project-development"
SCAN = ROOT / "skills" / READ / "scripts/inspect_project.py"
CHECK = ROOT / "skills" / NEW / "scripts/check_target.py"
inspect_project = runpy.run_path(str(SCAN))["inspect_project"]
check_target = runpy.run_path(str(CHECK))["check_target"]


def names(task, **options):
    return [item["primary"] for item in suggest(task, **options)]


class ProjectRoutes(unittest.TestCase):
    def test_project_requests(self):
        cases = {
            "接手混合仓库、识别技术栈和模块依赖": [READ],
            "从零创建可运行的库存系统": [NEW],
            "用 Java、Vue、TS 新建进销存系统": [NEW, "java-engineering", "javascript-typescript", "vue-engineering"],
            "参考本地样例用 Python 独立开发同类工具": [NEW, REF, "python-engineering"],
            "接着做上次的库存预警": [PLAN, "project-continuity"],
            "改库存字段前评估调用方": [READ, "change-impact-analysis"],
            "制定分阶段实施计划": [PLAN],
            "新建有单元测试的 Rust 命令行工具": [NEW, "automated-testing", "rust-engineering"],
            "参考 GitHub 项目用 Kotlin 开发类似应用": [NEW, "agent-reach", REF, "kotlin-engineering"],
            "只改 README 的错别字": [],
            "接手这个仓库，梳理模块依赖并拆解开发任务": [READ, PLAN],
            "继续上次未完成的库存预警功能": [PLAN, "project-continuity"],
            "build a new Rust CLI": [NEW, "rust-engineering"],
            "map the codebase, make an implementation plan": [READ, PLAN],
        }
        for request, expected in cases.items():
            with self.subTest(request=request):
                self.assertEqual(names(request), expected)

    def test_boundaries(self):
        for task in ["只读分析项目结构，不新建项目", "不要创建项目，仅分析技术栈",
                     "不要创建项目但请识别技术栈",
                     "只读检查项目结构", "分析这个项目的调用链"]:
            with self.subTest(task=task):
                self.assertEqual(names(task), [READ])
        for task in ["只给出方案，如何创建一个项目", "创建一个 Java 服务，只做规划",
                     "帮我创建这个项目的开发计划",
                     "create an app, plan only", "制定开发计划，不写代码"]:
            with self.subTest(task=task):
                self.assertEqual(names(task), [PLAN])
        self.assertEqual(names("用 Python 创建同类项目，不改参考项目"), [NEW, "python-engineering"])
        for task in ["只读分析原项目，另在新目录创建类似应用",
                     "创建项目，参考仓库只读",
                     "从只读的样例创建一个应用", "参考示例开发同类项目，下一步只做规划"]:
            with self.subTest(task=task):
                self.assertEqual(names(task), [NEW, REF])
        self.assertEqual(names("$agent-reach $project-creation 只读分析", offline=True), [])
        self.assertEqual(names("$project-creation 只读分析项目"), [])
        self.assertEqual(names("$project-planning $project-intelligence 私有项目"), [PLAN, READ])
        self.assertEqual(names("离线参考 GitHub 项目用 Kotlin 开发类似应用"), [NEW, REF, "kotlin-engineering"])

    def test_unrelated_work(self):
        for task in ["只修改已有服务的校验逻辑", "修正文案", "Java 和 Rust 怎么选", "不要新建项目",
                     "创建项目说明文档", "新建项目的单元测试", "创建项目 README",
                     "不创建项目，只补测试", "设计一个管理后台", "创建技能", "按复习计划上课",
                     "为已有项目创建服务单元测试", "评审项目代码", "如何创建一个项目"]:
            with self.subTest(task=task):
                self.assertTrue(set(names(task)).isdisjoint(releases.PROJECTS))


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.src = self.root / "参考"
        self.src.mkdir()
        self.dest = self.root / "new"

    def write(self, relative, text=""):
        path = self.src / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf8")
        return path

    def snapshot(self):
        return {p.relative_to(self.src): p.read_bytes() for p in self.src.rglob("*") if p.is_file()}

    def test_nine_module_inventory(self):
        self.write("package.json", '{"workspaces":["*"]}')
        self.write("java/build.gradle.kts", "JavaLanguageVersion.of(21)")
        self.write("java/src/Main.java")
        self.write("java/src/test/MainTest.java")
        self.write("jvm/build.gradle")
        self.write("jvm/src/Main.kt")
        self.write("mobile/build.gradle.kts", 'id("com.android.application")')
        self.write("mobile/src/MainActivity.kt")
        self.write("web/package.json", '{"devDependencies":{"vite":"6"},"engines":{"node":">=22"}}')
        self.write("web/pnpm-lock.yaml")
        self.write("web/vite.config.js")
        self.write("web/src/App.vue", '<script setup lang="ts">const n = 1</script>')
        self.write("cli/package.json", "{}")
        self.write("cli/index.mjs")
        self.write("py/pyproject.toml", '[project]\nrequires-python = ">=3.11"')
        self.write("py/__main__.py")
        self.write("rs/Cargo.toml", '[package]\nrust-version="1.79"')
        self.write("rs/src/bin/server.rs")
        self.write("mixed/pom.xml", "<java.version>17</java.version>")
        self.write("mixed/src/Main.kt")
        self.write("mixed/src/Model.java")
        for folder in ["target", "node_modules", "dist", ".git", ".venv", "vendor", "build"]:
            self.write(folder + "/package.json", "broken")
            self.write(folder + "/junk.js")
        before = self.snapshot()
        report = inspect_project(self.src)
        self.assertEqual(report["warnings"], [])
        by_path = {mod["path"]: mod for mod in report["modules"]}
        self.assertEqual({path: set(mod["languages"]) for path, mod in by_path.items()}, {
            ".": set(), "java": {"Java"}, "jvm": {"Kotlin"}, "mobile": {"Kotlin"},
            "web": {"TypeScript"}, "cli": {"JavaScript"}, "py": {"Python"},
            "rs": {"Rust"}, "mixed": {"Java", "Kotlin"}})
        self.assertTrue(by_path["."]["workspaces"])
        self.assertIn("Android", by_path["mobile"]["frameworks"])
        self.assertNotIn("Android", by_path["jvm"]["frameworks"])
        self.assertEqual(set(by_path["web"]["frameworks"]), {"Vue", "Vite"})
        self.assertIn("pnpm", by_path["web"]["tools"])
        self.assertEqual(by_path["java"]["versions"], {"Java": "21"})
        self.assertEqual(by_path["java"]["tests"], ["src/test/MainTest.java"])
        self.assertEqual(by_path["py"]["versions"], {"Python": ">=3.11"})
        self.assertIn("src/bin/server.rs", by_path["rs"]["entry_candidates"])
        self.assertEqual(self.snapshot(), before)

    def test_no_execution_or_raw_secrets(self):
        self.write("setup.py", 'open("RAN", "w").close()')
        self.write("package.json", '{"scripts":{"prepare":"echo secret"},"engines":{"node":"secret"}}')
        self.write(".env", "secret")
        self.write("README.md", "secret")
        self.write("site.vue", "<script>const secret = 42</script>")
        before = self.snapshot()
        output = subprocess.check_output([sys.executable, "-I", "-B", "-X", "utf8", SCAN, self.src],
                                         cwd=self.src, timeout=10)
        self.assertNotIn(b"secret", output)
        self.assertEqual(json.loads(output)["modules"][0]["languages"]["JavaScript"], "site.vue")
        self.assertEqual(before, self.snapshot())

    def test_unknown_and_conflicting_evidence(self):
        self.write("package.json", "{}")
        self.write("tsconfig.json", "{}")
        self.write("types.d.ts")
        self.write("build.gradle.kts", "JavaLanguageVersion.of(17)")
        self.write("pom.xml", "<java.version>21</java.version>")
        self.write("Cargo.toml", "[workspace]")
        self.write("pyproject.toml", "[project]\nnot valid")
        result = inspect_project(self.src)
        mod = result["modules"][0]
        self.assertEqual(mod["languages"], {})
        self.assertTrue(mod["workspaces"])
        self.assertIsNone(mod["versions"]["Java"])
        self.assertEqual(len(result["warnings"]), 2)

    def test_bounds(self):
        self.write("package.json", " " * 50 + "{}")
        self.write("bad/Cargo.toml", "[package]")
        for limit in ["MAX_FILES", "MAX_BYTES", "MAX_TOTAL"]:
            with self.subTest(limit=limit), patch.dict(inspect_project.__globals__, {limit: 1}):
                self.assertTrue(inspect_project(self.src)["warnings"])

    def test_target_cli_creates_nothing(self):
        cmd = [sys.executable, "-I", "-B", "-X", "utf8", CHECK, self.dest, "--reference", self.src]
        self.assertEqual(json.loads(subprocess.check_output(cmd, timeout=10))["state"], "absent")
        self.assertFalse(self.dest.exists())
        self.dest.mkdir()
        self.assertEqual(check_target(self.dest, [self.src])["state"], "empty")
        hidden = self.dest / ".gitignore"
        hidden.write_bytes(b"keep")
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(hidden.read_bytes(), b"keep")

    def test_overlap_ancestors_and_missing_references(self):
        for target in [self.src, self.src / "new", self.root]:
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "互相包含"):
                check_target(target, [self.src])
        self.dest.mkdir()
        with self.assertRaises(ValueError):
            check_target(self.dest, [self.src, self.dest])
        with self.assertRaises(OSError):
            check_target(self.dest, [self.root / "absent"])
        occupied = self.write("file", "keep")
        for target in [occupied, occupied / "child", "", self.root / "none" / ".." / "new"]:
            with self.subTest(target=target), self.assertRaises((OSError, ValueError)):
                check_target(target)
        self.assertEqual(occupied.read_text(), "keep")

    def test_linked_inputs(self):
        original = self.root / "outside"
        original.mkdir()
        private = original / "external.js"
        private.write_bytes(b"keep")
        os.link(private, self.src / "hard.js")
        alias = self.src / "alias"
        if os.name == "nt":
            subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                            "New-Item -ItemType Junction -Path alias -Target ../outside -ErrorAction Stop | Out-Null"],
                           cwd=self.src, check=True, timeout=15)
        else:
            alias.symlink_to(original, target_is_directory=True)
        self.assertEqual(inspect_project(self.src)["skipped_links_or_special"], 2)
        self.assertEqual(inspect_project(self.src)["modules"][0]["languages"], {})
        with self.assertRaises(ValueError):
            inspect_project(alias)
        with self.assertRaises(ValueError):
            check_target(alias / "app")
        with self.assertRaises(ValueError):
            check_target(self.dest, [alias])
        self.assertEqual(private.read_bytes(), b"keep")

    def test_symbolic_link_mode(self):
        # Windows may require a privilege to create symbolic links. Cover the
        # symlink stat mode separately from the real junction/hard link test.
        lstat = Path.lstat
        info = os.stat_result((stat.S_IFLNK, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        with patch.object(Path, "lstat", lambda p: info if p == self.src else lstat(p)):
            with self.assertRaises(ValueError):
                inspect_project(self.src)
            with self.assertRaises(ValueError):
                check_target(self.src / "nested")


class ProjectResources(unittest.TestCase):
    def test_pins_and_controls(self):
        for name in releases.PROJECTS:
            for field, value in [("version", "latest"), ("source", "wrong/repo"), ("network", "public")]:
                cfg = releases.settings()
                cfg[name][field] = value
                with self.subTest(name=name, field=field), self.assertRaises(ValueError):
                    releases.check_pins(cfg)
        cfg = releases.settings()
        del cfg[PLAN]["shared_snapshot"]
        with self.assertRaises(ValueError):
            releases.check_pins(cfg)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            for name, field in [(READ, "mode"), (NEW, "overwrite"), (PLAN, "publish")]:
                cfg = releases.policies()
                cfg[name][field] = True
                (root / "config/policies.yaml").write_text(yaml.safe_dump(cfg), encoding="utf8")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    releases.policies(root)

    def test_reference_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ["config", "vendor/awesome-copilot", "vendor/project-scaffolding", "vendor/spec-kit",
                           "vendor/jeffallan/feature-forge", *(f"skills/{n}" for n in releases.PROJECTS)]:
                shutil.copytree(ROOT / folder, root / folder)
            self.assertEqual(project_check(root), "5 份参考资料")
            entry = root / "skills" / PLAN / "SKILL.md"
            original = entry.read_text(encoding="utf8")
            entry.write_text(original.replace("handoff.md", "other.md"), encoding="utf8")
            with self.assertRaisesRegex(ValueError, PLAN):
                project_check(root)
            entry.write_text(original, encoding="utf8")
            (root / "vendor/spec-kit/extra.py").write_text("# unused", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "extra.py"):
                project_check(root)
