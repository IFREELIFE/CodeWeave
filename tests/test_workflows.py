import shutil
from pathlib import Path
import tempfile
import unittest

from index import catalog
from releases import ROOT
from route import suggest, workflows
from usage import counters


class Routing(unittest.TestCase):
    def test_offline_overrides_public_lookup(self):
        for limit in ["不要联网", "不用联网", "不需要联网", "禁止联网", "只在本地", "仅限本地",
                      "不要访问网络", "不要使用网络", "只允许本地", "offline", "local only", "no network", "do not browse"]:
            for prefix in ["", "$agent-reach "]:
                with self.subTest(limit=limit, prefix=prefix):
                    self.assertNotIn("agent-reach", [r["primary"] for r in
                                     suggest(f"{prefix}{limit}，审查 GitHub 仓库")])
        self.assertEqual([r["primary"] for r in suggest("仅在本地审查 GitHub 分支代码")],
                         ["open-code-review-delegate"])
        self.assertEqual(suggest("只读查询公开 GitHub Issue")[0]["primary"], "agent-reach")

    def test_admin_and_contracts(self):
        for phrase in ["设计一个订单管理后台", "后台管理界面", "给中文订单后台设计统一的深色主题",
                       "库存管理后台", "设计订单后台", "设计库存管理系统", "审查前端设计稿"]:
            with self.subTest(phrase=phrase):
                self.assertEqual([r["primary"] for r in suggest(phrase)], ["ui-ux-pro-max"])
        for phrase in ["评审 REST API 契约", "评审后台服务", "review REST API contract"]:
            with self.subTest(phrase=phrase):
                self.assertEqual([r["primary"] for r in suggest(phrase)], ["backend-architecture"])
        self.assertNotIn("backend-architecture", [r["primary"] for r in suggest("审查前端调用 REST API 的代码")])

    def test_multi_intent_limits(self):
        for phrase in ["设计后台服务和管理界面", "设计订单系统的 REST API 和后台管理界面"]:
            self.assertEqual({r["primary"] for r in suggest(phrase)}, {"ui-ux-pro-max", "backend-architecture"})
        self.assertEqual({r["primary"] for r in suggest("前端只调用现有接口，另为库存设计 REST API")},
                         {"modern-web-guidance", "backend-architecture"})
        self.assertNotIn("backend-architecture", [r["primary"] for r in suggest("纯前端，只调用现有 API 契约")])

    def test_mixed_language(self):
        for phrase in ["审查当前skill库", "查看 Skill 库", "检查ＳＫＩＬＬＳ　库", "review skills library"]:
            with self.subTest(phrase=phrase):
                self.assertEqual([r["primary"] for r in suggest(phrase)], ["manage-personal-skills"])
        for phrase in ["为订单设计 REST API，支持断网重试", "设计RESTful API", "设计一个后台服务，处理库存扣减",
                       "设计系统架构，考虑存储和容量", "设计用户接口", "REST API design", "设计 GraphQL API"]:
            with self.subTest(phrase=phrase):
                self.assertEqual([r["primary"] for r in suggest(phrase)], ["backend-architecture"])

    def test_interface_review_scope(self):
        def names(phrase):
            return [r["primary"] for r in suggest(phrase)]
        self.assertEqual(names("审查前端的界面设计，只给建议"), ["ui-ux-pro-max"])
        self.assertEqual(names("UI review"), ["ui-ux-pro-max"])
        self.assertEqual(names("设计一个后台管理界面"), ["ui-ux-pro-max"])
        self.assertEqual(names("审查前端代码与界面设计")[0], "open-code-review-delegate")
        self.assertEqual(names("界面设计与系统架构评审"), ["ui-ux-pro-max", "backend-architecture"])
        self.assertNotIn("backend-architecture", names("前端只调用现有接口，使用 REST API"))
        self.assertNotIn("open-code-review-delegate", names("preview 前端页面"))
        self.assertEqual(names("$backend-architecture 评审界面设计"), ["backend-architecture"])
        self.assertEqual(names("私有 GitHub 项目禁止联网"), [])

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

    def test_runtime_redirection(self):
        from install import bind, detach
        self.set_enabled(True)
        target = (self.root / "separate").resolve()
        target.mkdir()
        link = self.root / ".runtime"
        bind(target, link)
        try:
            with self.assertRaisesRegex(ValueError, "重定向"):
                counters(self.root, ("agent-reach", "success"))
            self.assertEqual(list(target.iterdir()), [])
        finally:
            detach(link, target)

    def test_canonical_checkout(self):
        self.set_enabled(True)
        self.assertEqual(counters(self.root / "config" / ".."), [])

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
