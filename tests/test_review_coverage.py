import unittest

from review_coverage import summarize, summary


def sample():
    return {"mode": "workspace", "total_files": 2, "reviewable_count": 1,
            "reviewable_files": [{"path": "engine.py"}], "excluded_count": 1,
            "excluded_files": [{"path": "技能.md", "exclude_reason": "unsupported_ext"}]}


class ReviewCoverage(unittest.TestCase):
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
