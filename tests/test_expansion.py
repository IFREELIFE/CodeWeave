import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from doctor import ROOT, architecture_check
from releases import check_pins, settings
from route import suggest


class Design(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)

    def invoke(self, *args, error=False):
        proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8",
                               ROOT / "skills/ui-ux-pro-max/scripts/design.py", *args],
                              capture_output=True, timeout=40, cwd=self.project, encoding="utf8")
        self.assertEqual(proc.returncode, 2 if error else 0, proc.stderr)
        self.assertEqual(list(self.project.iterdir()), [])
        return proc.stdout

    def design(self, phrase):
        data = json.loads(self.invoke(phrase, "--design-system", "--json", "--lang", "zh-Hans"))
        self.assertIsNone(data["persistence"])
        return data["design_system"]

    def test_chinese_dashboard(self):
        design = self.design("分析仪表盘 深色模式")
        self.assertEqual(design["category"], "Analytics Dashboard")
        self.assertEqual(design["color_mode"], "dark")
        self.assertEqual(design["typography"]["body"], "Noto Sans SC")
        self.assertEqual(self.design("分析仪表盘 不要深色模式")["color_mode"], "light")

    def test_products_and_style(self):
        self.assertEqual(self.design("电商网站")["category"], "E-commerce")
        self.assertEqual(self.design("极简个人主页")["category"], "Portfolio/Personal")
        result = json.loads(self.invoke("minimalism swiss", "--domain", "style", "--json"))
        self.assertEqual(result["results"][0]["Style Category"], "Minimalism & Swiss Style")

    def test_tokens_and_stack(self):
        css = self.invoke("分析仪表盘", "--design-system", "--tokens", "css")
        self.assertIn("--color-primary:", css)
        self.assertIn("--font-body:", css)
        result = json.loads(self.invoke("useReducer state", "--stack", "react", "--json"))
        self.assertIn("useReducer", result["results"][0]["Guideline"])

    def test_chart_contrast(self):
        before = json.loads(self.invoke("--contrast", "#1E40AF", "#111827"))
        after = json.loads(self.invoke("--contrast", "#60A5FA", "#111827"))
        self.assertFalse(before["at_least_3"])
        self.assertTrue(after["at_least_4_5"])
        self.assertEqual(json.loads(self.invoke("--contrast", "#000000", "#ffffff"))["ratio"], 21)
        self.invoke("--contrast", "invalid", "#111827", error=True)

    def test_no_file_switches(self):
        for flag in ("--persist", "--force", "--preview", "--output-dir=.", "--per", "--page=test"):
            with self.subTest(flag=flag):
                self.invoke("分析仪表盘", "--design-system", flag, error=True)
        self.invoke("--", "--preview", error=True)
        self.invoke("分析仪表盘", "--design-system", "--lang=--persist")

    def test_database(self):
        folder = ROOT / "vendor/ui-ux-pro-max/data"
        counts = json.loads((folder / "catalog-summary.json").read_text(encoding="utf8"))["counts"]
        for name, key in (("products", "products"), ("typography", "fontPairings"),
                          ("colors", "palettes"), ("ux-guidelines", "uxGuidelines")):
            with (folder / (name + ".csv")).open(encoding="utf8", newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))), counts[key])
        self.assertEqual(len(list((folder / "stacks").glob("*.csv"))), counts["stacks"])


class Architecture(unittest.TestCase):
    def test_both_modules_and_broken_reference(self):
        self.assertEqual(architecture_check(), "10 份参考资料")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "vendor/jeffallan"
            shutil.copytree(ROOT / "vendor/jeffallan", folder)
            (folder / "api-designer/references/openapi.md").unlink()
            with self.assertRaises(ValueError):
                architecture_check(root)

    def test_pins(self):
        cfg = settings()
        check_pins(cfg)
        cfg["backend-architecture"]["version"] = "main"
        with self.assertRaises(ValueError):
            check_pins(cfg)

    def test_scenarios(self):
        for task in ["个人博客后端架构", "设计订单和库存的事务边界", "多租户 SaaS 架构设计",
                     "数据库选型", "订单 API 设计与版本兼容", "支付回调幂等设计",
                     "评审系统架构的容灾与回滚", "设计小团队的后端架构，尽量简单"]:
            with self.subTest(task=task):
                self.assertEqual(suggest(task)[0]["primary"], "backend-architecture")

    def test_collaboration_and_exclusions(self):
        for phrase in ["给中文订单后台做一套统一的视觉设计系统", "电商网站设计", "极简个人主页"]:
            self.assertEqual(suggest(phrase)[0]["primary"], "ui-ux-pro-max")
        combined = {r["primary"] for r in suggest("全栈开发")}
        self.assertEqual(combined, {"ui-ux-pro-max", "backend-architecture"})
        self.assertEqual(suggest("审查订单服务的代码")[0]["primary"], "open-code-review-delegate")
        for phrase in ["只改文案", "前端只调用现有接口", "修复弹窗焦点", "只解释 HTTP 状态码"]:
            self.assertFalse(combined.intersection(r["primary"] for r in suggest(phrase)))
