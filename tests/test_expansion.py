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
        site = self.design("极简个人主页")
        self.assertEqual(site["category"], "Portfolio/Personal")
        self.assertEqual(site["style"]["id"], "minimalism-and-swiss-style")
        self.assertEqual(site["source_identities"]["style"], site["style"]["id"])
        self.assertNotEqual(self.design("个人主页 不要粗野主义")["style"]["id"], "brutalism")
        result = json.loads(self.invoke("minimalism swiss", "--domain", "style", "--json"))
        self.assertEqual(result["results"][0]["Style Category"], "Minimalism & Swiss Style")

    def test_theme_transitions(self):
        for phrase, target in [("从浅色模式切换到深色模式", "dark"), ("不要浅色模式，只要深色模式", "dark"),
                               ("不要浅色，只要深色", "dark"),
                               ("从深色模式切换到浅色模式", "light"), ("改为浅色模式，原来是深色模式", "light"),
                               ("不要 dark mode", "light"), ("light mode to dark mode", "dark")]:
            with self.subTest(phrase=phrase):
                design = self.design("分析仪表盘 " + phrase)
                self.assertEqual(design["color_mode"], target)
                self.assertEqual(design["category"], "Analytics Dashboard")
                self.assertEqual(design["source_derivations"]["pattern"], "app_shell")

    def test_explicit_overrides_and_outputs(self):
        common = ["极简个人主页 浅色模式", "--design-system", "--style", "flat-design", "--theme", "dark"]
        data = json.loads(self.invoke(*common, "--json"))["design_system"]
        self.assertEqual(data["color_mode"], "dark")
        self.assertEqual(data["style"]["id"], "flat-design")
        self.assertIn(data["style"]["name"], self.invoke(*common, "--format", "markdown"))
        self.assertIn(data["colors"]["background"], self.invoke(*common, "--tokens", "css"))
        self.assertIn("semantic", json.loads(self.invoke(*common, "--tokens", "dtcg")))
        self.invoke("个人主页", "--style", "flat-design", error=True)
        self.invoke("个人主页", "--design-system", "--style", "unknown-style", error=True)
        self.invoke("浅色模式和深色模式", "--design-system", error=True)

    def test_order_admin(self):
        d = self.design("中文订单后台 深色模式")
        self.assertEqual(d["source_derivations"]["pattern"], "app_shell")
        self.assertEqual(d["category"], "E-commerce")

    def test_negative_transitions(self):
        for phrase, mode in [("不要改为深色模式", "light"), ("不要改成深色模式", "light"),
                             ("不要把浅色模式改为深色模式", "light"),
                             ("维持浅色模式，不要切换为深色模式", "light"),
                             ("不要换成浅色模式", "dark"), ("别转为浅色模式", "dark"),
                             ("don't switch to dark mode", "light"), ("切换为深色模式", "dark")]:
            with self.subTest(phrase=phrase):
                design = self.design("分析仪表盘 " + phrase)
                self.assertEqual(design["color_mode"], mode)
                self.assertEqual(design["colors"]["background"], "#F8FAFC" if mode == "light" else "#0F172A")
        query = "库存管理后台 不要改为深色模式"
        css = self.invoke(query, "--design-system", "--tokens", "css")
        self.assertIn(self.design(query)["colors"]["background"], css)

    def test_internal_layout(self):
        for phrase, category in [("库存管理后台", "Inventory & Stock Management"),
                                 ("用户管理后台", "SaaS (General)"), ("后台管理界面", "SaaS (General)"),
                                 ("会员后台 深色模式", "SaaS (General)"), ("设计一个后台", "SaaS (General)"),
                                 ("智能家居管理后台", "Smart Home/IoT Dashboard"),
                                 ("订单管理后台", "E-commerce")]:
            with self.subTest(phrase=phrase):
                d = self.design(phrase)
                self.assertEqual(d["category"], category)
                self.assertEqual(d["source_derivations"]["pattern"], "app_shell")
                self.assertIn("Primary Data Table", d["pattern"]["sections"])
                self.assertNotRegex(d["pattern"]["sections"], r"Hero|CTA|Social proof")

    def test_marketing_page_not_admin(self):
        design = self.design("库存管理后台的营销落地页")
        self.assertNotEqual(design["source_derivations"]["pattern"], "app_shell")
        self.assertIn("Hero", design["pattern"]["sections"])
        self.assertEqual(self.design("库存管理后台，不要营销页")["source_derivations"]["pattern"], "app_shell")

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
