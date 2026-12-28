"""No external services or nonstandard compilers in this regression group."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

import yaml
import route
import service_lab as service
import stack_lab as stacks
from doctor import ROOT, review_files

resume = runpy.run_path(str(ROOT / "skills/project-continuity/scripts/resume_map.py"))
starter = runpy.run_path(str(ROOT / "skills/project-creation/scripts/scaffold.py"))
measure = runpy.run_path(str(ROOT / "tests/v6/measure.py"))


class Improvements(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_dependency_edges(self):
        graph = measure["observed"](ROOT)
        self.assertEqual({k: sorted(v) for k, v in graph.items() if v}, measure["EDGES"])

    def test_budget_keeps_responsibilities(self):
        rows = route.suggest("用 Java、Vue、TypeScript 创建库存管理系统")
        report = route.reading_plan([*rows, *rows], 2500)
        self.assertEqual([e["name"] for e in report["entries"]], [r["primary"] for r in rows])
        self.assertEqual(report["entries"][0]["phase"], "now")
        self.assertLessEqual(report["planned"], 2500)
        self.assertLess(report["planned"], report["total"])
        self.assertEqual(route.reading_plan(rows, 1)["planned"], 0)
        with self.assertRaises(ValueError):
            route.reading_plan(rows, 0)

    def test_starter_sources_are_reviewed_and_handoff_is_executable(self):
        files = set(review_files(ROOT))
        self.assertEqual(len(starter["PRESETS"]), 7)
        for preset, (sources, graph, _) in starter["PRESETS"].items():
            with self.subTest(name=preset):
                self.assertFalse(set(sources.values()) - files)
                root = self.root / preset
                info = starter["generate"](preset, root)
                self.assertFalse(info["verified"])
                self.assertEqual(info["files"], len(sources) + 3)
                nodes = json.loads((root / "impact.json").read_text("utf8"))
                self.assertEqual(nodes, graph)
                baseline = resume["snapshot"](root, nodes)
                self.assertFalse(resume["review"](baseline, baseline)["needs_review"])
                with self.assertRaises(ValueError):
                    starter["generate"](preset, root)

    def test_refuses_reference_overlap_or_occupied_target(self):
        p = self.root / "source"
        p.mkdir()
        with self.assertRaises(ValueError):
            starter["generate"]("fastapi", p / "child", [p])
        with self.assertRaises(ValueError):
            starter["generate"]("fastapi", ROOT / "tests/v6/forbidden")
        (p / "api.py").write_text("user")
        with self.assertRaises(ValueError):
            starter["generate"]("fastapi", p)
        self.assertEqual((p / "api.py").read_text(), "user")

    def test_trust_boundary_of_templates(self):
        path = self.root / "templates/products/python"
        path.mkdir(parents=True)
        (path / "requirements.txt").write_text("x")
        (path / "other").hardlink_to(path / "requirements.txt")
        with self.assertRaises(ValueError):
            starter["render"]("fastapi", self.root)

    def chain(self):
        nodes = {}
        for i, name in enumerate(("table:stock", "api:take", "component:order", "check:order")):
            f = str(i) + ".txt"
            (self.root / f).write_text(name)
            nodes[name] = dict(files=[f], needs=list(nodes)[-1:])
        return nodes, resume["snapshot"](self.root, nodes)

    def test_change_missing_and_removal(self):
        nodes, before = self.chain()
        (self.root / "0.txt").write_text("updated")
        result = resume["review"](before, resume["snapshot"](self.root, nodes))
        self.assertEqual(result["paths"]["check:order"], list(reversed(nodes)))
        (self.root / "0.txt").unlink()
        self.assertEqual(resume["review"](before, resume["snapshot"](self.root, nodes))["missing"], ["table:stock"])
        del nodes["table:stock"]
        nodes["api:take"]["needs"] = []
        result = resume["review"](before, resume["snapshot"](self.root, nodes))
        self.assertEqual(result["removed"], ["table:stock"])
        self.assertEqual(result["checks"], ["check:order"])

    def test_resume_mismatches_and_cycles(self):
        nodes, before = self.chain()
        for bad in (dict(schema=True), dict(schema=2), dict(workspace="elsewhere")):
            with self.assertRaises(ValueError):
                resume["review"](dict(before, **bad), before)
        stale = copy.deepcopy(before)
        stale["nodes"]["table:stock"]["files"] = {"../other": None}
        with self.assertRaises(ValueError):
            resume["review"](stale, before)
        nodes["table:stock"]["needs"] = ["api:take"]
        result = resume["review"](before, resume["snapshot"](self.root, nodes))
        self.assertTrue(result["blocked"])
        self.assertTrue(result["needs_review"])

    def test_deep_mutations_require_real_failure(self):
        self.assertEqual(len(stacks.EXERCISES), 7)
        for spec in stacks.EXERCISES.values():
            self.assertEqual(len(spec.faults), 2)
            for key in spec.faults:
                self.assertNotEqual(stacks.variant(spec, None), stacks.variant(spec, key))
                with self.assertRaises(ValueError):
                    stacks.validate(spec, key, subprocess.CompletedProcess([], 1, "ok/" + spec.smoke + "\n", "crash"))
        self.assertEqual(stacks.exercise("python", self.root)["detected"], ["propagate", "release"])

    def test_reclaim_inbox_and_fencing(self):
        service.create(self.root)
        self.assertEqual(service.alert(service.snapshot(self.root)), "no_traffic")
        service.submit(self.root, "east", "x", 2)
        with self.assertRaises(ValueError):
            service.submit(self.root, "east", "x", 1)
        old = service.claim(self.root, "east", "x", 0)
        self.assertIsNone(service.claim(self.root, "east", "x", 1))
        self.assertEqual(service.consume(self.root, old), "applied")
        now = service.LEASE
        fresh = service.claim(self.root, "east", "x", now)
        self.assertFalse(service.settle(self.root, old, now, True))
        self.assertEqual(service.consume(self.root, fresh), "duplicate")
        self.assertTrue(service.settle(self.root, fresh, now, True))
        self.assertEqual(service.alert(service.snapshot(self.root)), "reconciled")

    def test_last_lease_expires_into_quarantine(self):
        service.create(self.root)
        service.submit(self.root, "east", "x", 2)
        for i in range(service.BUDGET):
            self.assertIsNotNone(service.claim(self.root, "east", "x", i * service.LEASE))
        self.assertIsNone(service.claim(self.root, "east", "x", service.BUDGET * service.LEASE))
        self.assertEqual(service.alert(service.snapshot(self.root)), "quarantined")

    def test_service_manifests_agree(self):
        base = ROOT / "tests/services"
        compose = yaml.safe_load((base / "compose.yaml").read_text("utf8"))["services"]
        pod = yaml.safe_load((base / "job.yaml").read_text("utf8"))["spec"]["template"]["spec"]
        self.assertFalse(pod["automountServiceAccountToken"])
        self.assertEqual({row["name"] for row in pod["containers"]}, set(compose))
        for row in pod["containers"]:
            service_config = compose[row["name"]]
            self.assertEqual(service_config["network_mode"], "none")
            self.assertRegex(row["image"], r"@sha256:[0-9a-f]{64}$")
            self.assertEqual(row["image"], service_config["image"])
            self.assertTrue(row["securityContext"]["readOnlyRootFilesystem"])
            self.assertTrue((base / (row["name"] + ".sh")).is_file())
