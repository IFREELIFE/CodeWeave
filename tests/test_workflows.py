import shutil
from pathlib import Path
import tempfile
import unittest

from index import catalog
from releases import ROOT
from route import suggest, workflows
from usage import counters


class Routing(unittest.TestCase):
    def test_primary(self):
        samples = {
            "更新个人技能库索引": "manage-personal-skills",
            "帮我审查前端代码，只报告": "open-code-review-delegate",
            "实现响应式布局和弹窗": "modern-web-guidance",
            "核对 GitHub Issue 回复是否完整": "agent-reach",
            "按已有复习计划上课": "study-by-date",
            "热点开着，帮我检查以太网": "windows-ethernet-check",
        }
        for phrase, name in samples.items():
            with self.subTest(name=name):
                self.assertEqual(suggest(phrase)[0]["primary"], name)

    def test_exclusions(self):
        for phrase in ["今天几号", "Wi-Fi 信号差", "前端只改文案", "私有 GitHub 链接",
                       "禁止联网，读取 GitHub", "$agent-reach 读取私有链接", "纯后端", "考试时间通知", "review project"]:
            with self.subTest(phrase=phrase):
                self.assertEqual(suggest(phrase), [])

    def test_collaboration(self):
        match = suggest("实现一个弹窗")[0]
        self.assertIn("open-code-review-delegate", match["follow"])
        self.assertNotIn("agent-reach", match["follow"])
        self.assertEqual([r["primary"] for r in suggest("$study-by-date 学习 CSS")], ["study-by-date"])
        self.assertEqual(suggest("实现一个显示 $100 的弹窗")[0]["primary"], "modern-web-guidance")

    def test_unknown_collaborator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "config", root / "config")
            p = root / "config/workflows.yaml"
            p.write_text(p.read_text("utf8").replace("    open-code-review-delegate:",
                                                      "    undefined-skill:", 1), encoding="utf8")
            with self.assertRaises(ValueError):
                workflows(root)


class Usage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "config", self.root / "config")
        self.path = self.root / "config/policies.yaml"
        self.set_enabled(False)

    def set_enabled(self, flag):
        text = self.path.read_text("utf8")
        self.path.write_text(text.replace("statistics: " + str(not flag).lower(),
                                          "statistics: " + str(flag).lower()), encoding="utf8")

    def test_disabled(self):
        self.assertIsNone(counters(self.root, ("agent-reach", "success")))
        self.assertIsNone(counters(self.root))
        self.assertFalse((self.root / ".runtime").exists())

    def test_summary(self):
        self.set_enabled(True)
        self.assertEqual(counters(self.root), [])
        for result in ["success", "network", "success"]:
            counters(self.root, ("agent-reach", result))
        self.assertEqual(counters(self.root), [("agent-reach", "network", 1), ("agent-reach", "success", 2)])
        self.set_enabled(False)
        self.assertIsNone(counters(self.root, ("agent-reach", "success")))
        self.set_enabled(True)
        self.assertEqual(counters(self.root)[1][-1], 2)

    def test_unstructured_rejected(self):
        self.set_enabled(True)
        for record in [("agent-reach", "free text"), ("unknown skill", "other")]:
            with self.assertRaises(ValueError):
                counters(self.root, record)
        self.assertFalse((self.root / ".runtime").exists())

    def test_index_switch(self):
        shutil.copytree(ROOT / "skills", self.root / "skills")
        self.assertNotIn("--record", catalog(self.root))
        self.set_enabled(True)
        self.assertIn("--record", catalog(self.root))
