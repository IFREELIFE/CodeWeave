"""Run inside the isolated Reach environment. No connections or real account access."""
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
cli = runpy.run_path(str(ROOT / "skills/agent-reach/scripts/public.py"))
from agent_reach.channels import github, v2ex
from agent_reach.runtime import dispatch, state
from agent_reach.runtime.result import RATE_LIMITED, ReachError


class Reach(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        context = patch.dict(os.environ, {"TEMP": tmp.name, "GH_TOKEN": "fixture"})
        context.start()
        self.addCleanup(context.stop)
        for mock in [patch.object(tempfile, "tempdir", tmp.name),
                     patch("socket.getaddrinfo", side_effect=AssertionError("no live network"))]:
            mock.start()
            self.addCleanup(mock.stop)

    def read(self, channel, *flags):
        with patch.object(sys, "argv", ["public.py", channel, "read",
                  "owner/repo/issues/1" if channel == "github" else "123", *flags]), \
                patch.object(sys, "stdout", io.TextIOWrapper(io.BytesIO(), encoding="utf8")) as out:
            cli["main"]()
            out.flush()
            return json.loads(out.buffer.getvalue())

    def test_github(self):
        def response(path, timeout):
            if "comments?" not in path:
                return b'{"comments": 154}'
            n = int(parse_qs(urlsplit(path).query)["page"][0])
            data = range(1, 101) if n == 1 else range(100, 155)
            return json.dumps([{"id": i, "body": f"note{i}"} for i in data]).encode()
        with patch.object(github, "_api_get", side_effect=response):
            result = self.read("github")
            self.assertTrue(result["meta"]["coverage"]["complete"])
            self.assertEqual(result["items"][0]["text"].count("@"), 154)
            self.assertNotIn("GH_TOKEN", os.environ)
            self.assertFalse(Path.cwd().is_relative_to(ROOT))
            part = self.read("github", "--max-pages", "1")
            self.assertEqual(part["meta"]["coverage"]["reason"], "page_limit")
            self.assertIn("PARTIAL_RESULT", part["meta"]["warnings"])

    def test_repeated_page_and_denied_health_write(self):
        sample = [b'{"comments":74}', b'[{"id":1}]', b'[{"id":1}]']
        with patch.object(github, "_api_get", side_effect=sample), patch.object(state, "mutate", side_effect=PermissionError):
            result = self.read("github")
            self.assertTrue(result["ok"])
            self.assertEqual(result["meta"]["coverage"]["reason"], "no_progress")
            self.assertIn("STATE_WRITE_FAILED", result["meta"]["warnings"])

    def test_v2ex(self):
        def fetch(url):
            if "topics" in url:
                return [{"id": 123, "replies": 70}]
            n = int(parse_qs(urlsplit(url).query)["page"][0])
            return [{"id": i} for i in range((n-1)*20, min(n*20, 70))]
        with patch.object(v2ex, "_get_json", side_effect=fetch):
            info = self.read("v2ex")["meta"]["coverage"]
            self.assertEqual((info["received"], info["pages"], info["complete"]), (70, 4, True))

    def test_partial(self):
        with patch.object(v2ex, "_get_json", side_effect=[[{"id": 123, "replies": 2}], [{"id": 1}], TimeoutError()]):
            result = self.read("v2ex")
            self.assertFalse(result["meta"]["coverage"]["complete"])
            self.assertEqual(len(result["items"][0]["raw"]["replies"]), 1)

    def test_cooldown(self):
        with patch.object(github, "_api_get", side_effect=[b'{"comments": 2}', ReachError(RATE_LIMITED, "stop")]) as mock:
            self.assertEqual(self.read("github")["error"]["code"], RATE_LIMITED)
            self.assertEqual(self.read("github")["error"]["code"], RATE_LIMITED)
            self.assertEqual(mock.call_count, 2)

    def test_readme(self):
        sys.path.insert(0, str(ROOT/"skills/agent-reach/scripts"))
        from discussion import reader
        with patch.object(github, "_api_get", side_effect=[b'{}', b'x'*50001]):
            info = reader("github", 5)(target="a/b", timeout=5)[0]["coverage"]
            self.assertEqual((info["received"], info["expected"], info["complete"]), (50000, 50001, False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
