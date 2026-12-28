from pathlib import Path
import json
import runpy
import tempfile
import unittest

from doctor import ROOT

scan = runpy.run_path(str(ROOT / "skills/project-intelligence/scripts/inspect_project.py"))["inspect_project"]
plan = runpy.run_path(str(ROOT / "skills/multi-repo-delivery/scripts/batches.py"))["plan"]


class ModuleGraph(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def write(self, name, data=""):
        dst = self.root / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(data, encoding="utf8")

    def test_mixed_modules_and_downstream_batches(self):
        self.write("ui/package.json", '{"dependencies":{"@x/sdk":"workspace:*"}}')
        self.write("sdk/package.json", '{"name":"@x/sdk","devDependencies":{"types":"file:../types"}}')
        self.write("types/package.json", '{}')
        self.write("worker/Cargo.toml", '[dependencies]\ncommon={path="../common"}')
        self.write("common/Cargo.toml", '[package]\nname="lib"')
        self.write("api/pyproject.toml", '[tool.uv.sources]\nlib={path="../lib"}')
        self.write("lib/pyproject.toml", '[project]\nname="lib"')
        self.write("jvm/settings.gradle.kts", 'include(":core",":app")')
        self.write("jvm/app/build.gradle.kts", 'implementation(project(":core"))')
        self.write("jvm/core/build.gradle")
        gav = '<groupId>org.demo</groupId><artifactId>common</artifactId>'
        self.write("java/pom.xml", '<project xmlns="urn:test">' + gav + '</project>')
        self.write("cli/pom.xml", '<project><dependencies><dependency>' + gav + '</dependency></dependencies></project>')
        info = scan(self.root)["dependencies"]
        self.assertEqual(info["unresolved"], [])
        self.assertEqual(len(info["evidence"]), 6)
        for src, dest in [("jvm/app", "jvm/core"), ("worker", "common"), ("cli", "java"), ("api", "lib")]:
            self.assertEqual(info["graph"][src], [dest])
        self.assertEqual(plan(info["graph"], ["types"])["batches"], [["types"], ["sdk"], ["ui"]])

    def test_ambiguous_or_external_declarations(self):
        self.write("a/package.json", '{"name":"shared"}')
        self.write("b/package.json", '{"name":"shared"}')
        self.write("package.json", '{"dependencies":{"shared":"workspace:*","item":"file:../private-demo"}}')
        self.write("Cargo.toml", '[dependencies]\na={workspace=true}')
        self.write("pom.xml", '<!DOCTYPE project><project/>')
        report = scan(self.root)
        self.assertTrue(report["warnings"])
        self.assertNotIn("private-demo", json.dumps(report))
        self.assertEqual(report["dependencies"]["graph"]["."], [])
        self.assertEqual(len(report["dependencies"]["unresolved"]), 3)

    def test_commented_project_is_not_dependency(self):
        self.write("settings.gradle.kts", 'include(":a",":b")')
        self.write("a/build.gradle.kts", 'dependencies { implementation(project(":b")) }')
        self.write("b/build.gradle.kts", 'plugins { java } // implementation(project(":a"))\n'
                   '/* dependencies {\nimplementation(project(":a")) } */\n'
                   'val url="https://service" /* project(":a") */')
        info = scan(self.root)["dependencies"]
        self.assertEqual(plan(info["graph"], ["b"])["batches"], [["b"], ["a"]])

    def test_gui_alias(self):
        self.write("Cargo.toml", '[package]\nname="demo"\n[dependencies]\nui={package="eframe",version="0.32"}')
        self.assertEqual(scan(self.root)["modules"][0]["frameworks"], {"eframe": "Cargo.toml"})

    def test_nested_kotlin_comment_does_not_create_cycle(self):
        self.write("settings.gradle.kts", 'include(":a",":b",":c")')
        self.write("a/build.gradle.kts", 'dependencies { implementation(project(":b")) }')
        self.write("b/build.gradle.kts", 'val url = "https://example.test/*"\n'
                   '/* outer /* inner /* deepest */ */ implementation(project(":a")) */\n'
                   'dependencies { implementation(project(":c")) }')
        self.write("c/build.gradle.kts", 'plugins { java }')
        info = scan(self.root)["dependencies"]
        self.assertEqual(info["graph"]["b"], ["c"])
        self.assertEqual(plan(info["graph"], ["c"])["batches"], [["c"], ["b"], ["a"]])

    def test_groovy_block_comment_ends_at_first_closer(self):
        self.write("settings.gradle", 'include ":a",":b"')
        self.write("a/build.gradle", '/* comment with /* marker */ implementation project(":b")')
        self.write("b/build.gradle", 'plugins { id "java" }')
        self.assertEqual(scan(self.root)["dependencies"]["graph"]["a"], ["b"])
