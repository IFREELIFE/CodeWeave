"""Same input/output contracts for the previous release and the working copy."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from route import suggest

BACK = "backend-architecture"
WEB = "modern-web-guidance"
UI = "ui-ux-pro-max"
OCR = "open-code-review-delegate"


def generate(query, *options, output="--json"):
    return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8",
                           ROOT / "skills/ui-ux-pro-max/scripts/design.py",
                           query, "--design-system", "--lang", "zh-Hans", output, *options],
                          capture_output=True, encoding="utf8", timeout=40)


class ReleaseContracts(unittest.TestCase):
    def test_restrictions(self):
        for phrase in ["别联网", "不准联网", "不能联网，只看本地", "严禁联网", "private", "confidential"]:
            for prefix in ["", "$agent-reach "]:
                with self.subTest(phrase=phrase, prefix=prefix):
                    self.assertEqual(suggest(prefix + phrase + " GitHub repository"), [])
        self.assertEqual([r["primary"] for r in suggest("不准联网，审查 GitHub 代码")], [OCR])
        self.assertEqual(suggest("查公开 GitHub 仓库")[0]["primary"], "agent-reach")

    def test_deliverables(self):
        cases = {
            "设计后端架构并调用现有接口": {BACK},
            "设计一个调用现有接口的后端架构": {BACK},
            "设计一个调用已有 API 的后端服务": {BACK},
            "前端调用现有接口\n后端设计 REST API": {BACK, WEB},
            "前端只调用现有接口；后端设计 REST API": {BACK, WEB},
            "为库存管理后台设计 REST API": {BACK},
            "设计用户管理后台的后端架构": {BACK},
            "评审订单管理后台的服务拆分方案": {BACK},
            "设计订单管理后台的数据库表": {BACK, "database-engineering"},
            "审查用户管理后台的后端代码": {OCR},
            "只设计后端架构，不做 UI 设计": {BACK},
            "仅评审 UI，不要审查代码": {UI},
            "设计一个订单管理后台和后端架构": {UI, BACK},
            "设计后台服务和管理界面": {UI, BACK},
            "设计库存管理后台登录页，另为订单设计接口": {UI, BACK},
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                self.assertEqual({r["primary"] for r in suggest(phrase)}, expected)

    def design(self, query, *args):
        proc = generate(query, *args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)["design_system"]

    def test_page_content(self):
        for phrase, marker in [
                ("订单管理后台的登录页", "Password or passkey"), ("用户管理后台的密码重置页", "New password"),
                ("订单管理后台的新增订单表单", "Save / Cancel"), ("注册页面", "Create account"),
                ("分析仪表盘", "Trend charts"), ("库存管理后台的订单详情页", "Grouped fields"),
                ("用户管理后台的设置页", "Settings groups"), ("订单管理后台，不需要落地页", "Primary Data Table"),
                ("库存管理后台，不要做成营销落地页", "Primary Data Table"),
                ("订单管理后台，不是营销落地页", "Primary Data Table"),
                ("库存管理后台的产品介绍页", "Hero")]:
            with self.subTest(phrase=phrase):
                sections = self.design(phrase)["pattern"]["sections"]
                self.assertIn(marker, sections)
                if marker != "Primary Data Table":
                    self.assertNotIn("Primary Data Table", sections)
        result = self.design("库存管理后台的营销落地页", "--density", "8")
        self.assertIn("Hero", result["pattern"]["sections"])

    def test_default_and_negation(self):
        for phrase in ["不允许改为深色模式", "不要把当前的浅色主题改成深色主题",
                       "默认浅色模式，支持切换到深色模式", "允许深色主题，默认浅色模式"]:
            with self.subTest(phrase=phrase):
                d = self.design("分析仪表盘 " + phrase)
                self.assertEqual(d["color_mode"], "light")
                self.assertEqual(d["colors"]["background"], "#F8FAFC")


class ExplicitInputs(unittest.TestCase):
    def test_local_only(self):
        for limit in ["保密", "非公开", "禁止外联", "内部仓库"]:
            self.assertEqual(suggest("$agent-reach " + limit + " GitHub"), [])
        self.assertEqual(suggest("$agent-reach GitHub", offline=True), [])
        self.assertEqual(suggest("$backend-architecture", offline=True)[0]["primary"], BACK)
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", ROOT / "scripts/route.py"],
                              input="GitHub " + "x" * 4100 + "\n严禁联网", encoding="utf8",
                              capture_output=True, check=True, timeout=10)
        self.assertNotIn("agent-reach", proc.stdout)

    def test_login_with_optional_dark(self):
        query = "设计订单管理后台的登录页，默认浅色模式，支持切换深色，不需要营销内容"
        for options in [[], ["--page-type", "login", "--theme", "light", "--allow-theme", "dark"]]:
            d = json.loads(generate(query, *options).stdout)["design_system"]
            self.assertEqual(d["page_type"], "login")
            self.assertEqual(d["color_mode"], "light")
            self.assertEqual(d["theme_policy"], {"default": "light", "allowed": ["dark", "light"], "excluded": []})
            self.assertNotRegex(d["pattern"]["sections"], "Hero|Data Table")
        md = generate("订单管理后台", "--page-type", "login", output="--format=markdown")
        self.assertIn("Account recovery", md.stdout)

    def test_english_dashboard(self):
        proc = generate("Create an admin dashboard, default light mode, support switching to dark mode",
                        output="--format=markdown")
        self.assertIn("Trend charts", proc.stdout)
        self.assertIn("Default light", proc.stdout)
        self.assertIn("Allowed dark, light", proc.stdout)

    def test_forbidden_modes(self):
        d = json.loads(generate("分析仪表盘", "--exclude-theme", "dark").stdout)["design_system"]
        self.assertEqual(d["theme_policy"], {"default": "light", "allowed": ["light"], "excluded": ["dark"]})
        for flags in [("--theme", "dark", "--exclude-theme", "dark"),
                      ("--allow-theme", "light", "--exclude-theme", "light"),
                      ("--page-type", "invalid")]:
            proc = generate("库存管理后台", *flags)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(proc.stdout)


if __name__ == "__main__":
    unittest.main()
