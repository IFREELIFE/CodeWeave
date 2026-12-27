"""Offline contracts for the three engineering skills and their curated references."""
import contextlib
import io
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

import releases
from doctor import ROOT, reference_check
from route import suggest

DEBUG = "systematic-debugging"
TEST = "automated-testing"
DB = "database-engineering"
BACK = "backend-architecture"


def names(task, **kwargs):
    return [row["primary"] for row in suggest(task, **kwargs)]


class EngineeringRoutes(unittest.TestCase):
    def test_debugging(self):
        for task in ["排查这个报错", "定位线上错误", "修复这个 BUG", "查根因，只读，不要补测试",
                     "排查订单管理后台报错", "排查管理后台的故障", "debug a failing test", "接口并发重复写入，先排查，不改代码"]:
            with self.subTest(task=task):
                self.assertEqual(names(task), [DEBUG])
        self.assertTrue({BACK, TEST, DB} <= suggest("最小复现")[0]["follow"].keys())

    def test_testing(self):
        for task in ["只补测试，不改业务代码", "补单测", "制定自动化测试策略", "为注册流程写 Playwright 用例",
                     "给管理后台补回归测试", "write unit tests", "flaky tests", "写注册表单测试用例",
                     "只给端到端测试方案，不运行测试"]:
            with self.subTest(task=task):
                self.assertEqual(names(task), [TEST])

    def test_database(self):
        for task in ["离线分析 SQL 执行计划，不连库", "优化这条 SQL", "分析慢查询的索引代价",
                     "PostgreSQL 索引怎么加", "只读核对表结构和唯一约束", "数据库迁移与回滚",
                     "设计订单表，给出主外键", "帮我写一个 SQL", "review query plan", "MySQL EXPLAIN ANALYZE", "管理后台慢查询"]:
            with self.subTest(task=task):
                self.assertEqual(names(task), [DB])
        self.assertEqual(names("设计订单管理后台的数据库表"), [DB, BACK])
        self.assertEqual(names("数据库选型"), [BACK])

    def test_controls(self):
        for task in ["测试网速", "网速测试失败", "做一次功能测试", "只运行现有单元测试", "跑一下集成测试",
                     "只跑现有单测", "不用排查这个 bug", "项目执行计划", "文档索引", "debugger settings", "只改文案，提到自动化测试"]:
            with self.subTest(task=task):
                self.assertEqual(names(task), [])
        self.assertEqual(names("以太网测试失败"), ["windows-ethernet-check"])
        self.assertEqual(names("优化前端列表结构"), ["modern-web-guidance"])
        self.assertEqual(names("界面设计，不改表结构"), ["ui-ux-pro-max"])
        self.assertEqual(names("只审查提交中的代码差异，关注回归测试"), ["open-code-review-delegate"])
        self.assertEqual(names("更新技能索引"), ["manage-personal-skills"])
        self.assertEqual(names("只审查代码差异，关注重复写入和慢查询"), ["open-code-review-delegate"])

    def test_multiple_and_declined_tasks(self):
        self.assertEqual(names("订单重复写入，补回归测试\n再检查唯一约束"), [DEBUG, TEST, DB])
        self.assertEqual(names("定位根因，不写单元测试"), [DEBUG])
        self.assertEqual(names("只设计接口，不涉及表结构"), [BACK])
        self.assertEqual(names("不要补单测，改写这条 SQL"), [DB])
        self.assertEqual(names("只补测试，重现重复写入"), [TEST])
        self.assertEqual(names("不写单元测试，补集成测试"), [TEST])
        self.assertEqual(names("debug failed payment, do not add unit tests"), [DEBUG])

    def test_offline(self):
        task = "$agent-reach $automated-testing $database-engineering $systematic-debugging"
        self.assertEqual(names(task, offline=True), [TEST, DB, DEBUG])
        self.assertEqual(names("只读查询本地 GitHub 项目中 SQL 的执行计划"), [DB])
        self.assertEqual(names("私有 GitHub 仓库，补回归测试"), [TEST])
        self.assertEqual(names("$database-engineering 只读检查，不连接数据库"), [DB])


class EngineeringReferences(unittest.TestCase):
    def test_pins_and_network(self):
        for name in [DEBUG, TEST, DB]:
            for field, value in [("source", "other/repo"), ("version", "b" * 40), ("network", "public")]:
                cfg = releases.settings()
                cfg[name][field] = value
                with self.subTest(name=name, field=field), self.assertRaises(ValueError):
                    releases.check_pins(cfg)

    def test_reference_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            for name in [DEBUG, TEST, DB]:
                cfg = releases.policies()
                cfg[name]["mode"] = "execute"
                (root / "config/policies.yaml").write_text(yaml.safe_dump(cfg), encoding="utf8")
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                    releases.policies(root)

    def test_reference_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ["config", "vendor/jeffallan", *(f"skills/{n}" for n in (DEBUG, TEST, DB))]:
                shutil.copytree(ROOT / folder, root / folder)
            self.assertEqual(reference_check(root), "13 份参考资料")
            entry = root / "skills" / TEST / "SKILL.md"
            original = entry.read_text(encoding="utf8")
            entry.write_text(original.replace("api-mocking.md", "unit-testing.md"), encoding="utf8")
            with self.assertRaisesRegex(ValueError, TEST):
                reference_check(root)
            entry.write_text(original, encoding="utf8")
            (root / "vendor/jeffallan/sql-pro/extra.py").write_text("# unused", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "extra.py"):
                reference_check(root)

    def test_updates_share_one_lookup_per_snapshot(self):
        cfg = releases.settings()
        module = runpy.run_path(str(ROOT / "scripts/check-updates.py"))
        main = module["main"]
        for options in [[], ["--online"]]:
            calls = []

            def lookup(name):
                calls.append(name)
                return cfg[name]["version"]

            output = io.StringIO()
            with patch.dict(main.__globals__, latest=lookup), patch.object(sys, "argv", ["check", *options]):
                with contextlib.redirect_stdout(output):
                    self.assertEqual(main(), 0)
            self.assertEqual(len(calls), len(releases.BUNDLES) + 1 + len(set(releases.SNAPSHOTS.values()))
                             if options else 0)
            for name in releases.JEFFALLAN:
                self.assertIn(name, output.getvalue())
