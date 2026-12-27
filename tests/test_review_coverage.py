import unittest

from review_coverage import summarize, summary


def sample():
    return {"mode": "workspace", "total_files": 2, "reviewable_count": 1,
            "reviewable_files": [{"path": "engine.py"}], "excluded_count": 1,
            "excluded_files": [{"path": "技能.md", "exclude_reason": "unsupported_ext"}]}


class ReviewCoverage(unittest.TestCase):
    def test_recreated_path(self):
        preview = sample()
        preview["reviewable_files"][0]["status"] = "added"
        preview["excluded_files"][0] = dict(path="engine.py", status="deleted", exclude_reason="deleted")
        files = ["engine.py"]
        data = summarize(preview, files, reviewed_status=[("engine.py", "added")])
        self.assertEqual(data["total_files"], 2)
        self.assertEqual(data["reviewed_percent"], 50)
        self.assertEqual(data["ocr_percent"], 50)
        self.assertEqual(data["remaining"], files)
        self.assertEqual([(r["status"], r["reviewed"]) for r in data["files"]],
                         [("added", True), ("deleted", False)])
        self.assertEqual(summarize(preview, files, reviewed_status=[
            ("engine.py", "added"), ("engine.py", "deleted")])["reviewed_percent"], 100)
        with self.assertRaisesRegex(ValueError, "reviewed-status"):
            summarize(preview, files, files)
        with self.assertRaises(ValueError):
            summarize(preview, files, reviewed_status=[("engine.py", "modified")])

    def test_invalid_duplicate_identity(self):
        preview = sample()
        preview["excluded_files"][0]["path"] = "engine.py"
        with self.assertRaisesRegex(ValueError, "计数不一致"):
            summarize(preview, ["engine.py"])

    def test_selection_is_not_completion(self):
        result = summarize(sample(), ["engine.py", "技能.md"])
        self.assertEqual(result["ocr_percent"], 50)
        self.assertEqual(result["reviewed_percent"], 0)
        self.assertEqual(result["supplemental"], ["技能.md"])
        self.assertEqual(result["excluded_reasons"], {"unsupported_ext": 1})

    def test_union_and_manual_confirmation(self):
        result = summarize(sample(), ["engine.py", "new.py"], ["技能.md", "技能.md", "engine.py"])
        self.assertEqual(result["total_files"], 3)
        self.assertEqual(result["reviewed_files"], 2)
        self.assertEqual(result["reviewed_percent"], 66.67)
        self.assertEqual(result["remaining"], ["new.py"])
        self.assertEqual(result["git_only"], ["new.py"])
        self.assertEqual(result["ocr_only"], ["技能.md"])

    def test_invalid_scope(self):
        with self.assertRaises(ValueError):
            summarize(sample(), [], ["unrelated.py"])
        with self.assertRaises(ValueError):
            summarize(dict(sample(), total_files=3), [])

    def test_no_changes(self):
        preview = dict(sample(), total_files=0, excluded_count=0, reviewable_count=0,
                       reviewable_files=[], excluded_files=[])
        data = summarize(preview, [])
        self.assertIsNone(data["ocr_percent"])
        self.assertIsNone(data["reviewed_percent"])
        self.assertIn("无变更", summary(data))
